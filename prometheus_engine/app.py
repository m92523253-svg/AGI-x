from __future__ import annotations

import hmac
import json
import os
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from fastapi import FastAPI, HTTPException, Query, Header
from starlette.requests import Request as StarletteRequest
from starlette.responses import JSONResponse
from pydantic import BaseModel, Field, ConfigDict

from .math_api import MATH_CAPABILITIES, MATH_ROUTER
from .router import RouteStatus
from prometheus_learning.api import router as learning_router

DB = Path(os.getenv("PROMETHEUS_DB", "prometheus.sqlite3"))
MODEL_ENDPOINT = os.getenv("PROMETHEUS_MODEL_ENDPOINT", "").strip()
MODEL_NAME = os.getenv("PROMETHEUS_MODEL", "").strip()
MODEL_API_KEY = (os.getenv("PROMETHEUS_API_KEY") or os.getenv("OPENROUTER_API_KEY") or "").strip()
VERIFIER_TOKEN = os.getenv("PROMETHEUS_VERIFIER_TOKEN", "").strip()
TRUSTED_VERIFIERS = {v.strip() for v in os.getenv("PROMETHEUS_TRUSTED_VERIFIERS", "").split(",") if v.strip()}
ACCESS_TOKEN = os.getenv("PROMETHEUS_ACCESS_TOKEN", "").strip()
MODEL_TIMEOUT = float(os.getenv("PROMETHEUS_MODEL_TIMEOUT", "90"))
MAX_PROMPT_CHARS = int(os.getenv("PROMETHEUS_MAX_PROMPT_CHARS", "30000"))

app = FastAPI(
    title="PROMETHEUS Independent Research Engine",
    version="2.0.0",
    description="Independent, evidence-aware research API. Model-generated claims are not self-verified.",
)
app.include_router(learning_router)


@app.middleware("http")
async def require_api_access_token(request: StarletteRequest, call_next):
    # Health/readiness probes and API documentation remain public.
    if request.url.path in {"/", "/health", "/ready", "/docs", "/openapi.json", "/redoc"}:
        return await call_next(request)
    supplied = request.headers.get("authorization", "")
    if not ACCESS_TOKEN or not supplied.startswith("Bearer ") or not hmac.compare_digest(
        supplied[7:], ACCESS_TOKEN
    ):
        return JSONResponse(status_code=401, content={"detail": "Valid PROMETHEUS bearer token required."})
    return await call_next(request)


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def connect() -> sqlite3.Connection:
    DB.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB, timeout=15)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys=ON")
    connection.execute("PRAGMA journal_mode=WAL")
    connection.execute("PRAGMA busy_timeout=15000")
    return connection


def init_db() -> None:
    with connect() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS sessions(
          id TEXT PRIMARY KEY, title TEXT NOT NULL, objective TEXT NOT NULL,
          status TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS messages(
          id TEXT PRIMARY KEY, session_id TEXT NOT NULL REFERENCES sessions(id),
          role TEXT NOT NULL CHECK(role IN ('user','assistant','system')),
          content TEXT NOT NULL, model TEXT, created_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_messages_session ON messages(session_id, created_at);
        CREATE TABLE IF NOT EXISTS evidence(
          id TEXT PRIMARY KEY, session_id TEXT NOT NULL REFERENCES sessions(id),
          kind TEXT NOT NULL, claim TEXT NOT NULL, source TEXT NOT NULL,
          confidence TEXT NOT NULL, verification_status TEXT NOT NULL,
          provenance_json TEXT NOT NULL, created_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_evidence_session ON evidence(session_id, created_at);
        CREATE TABLE IF NOT EXISTS csg(
          genome_id TEXT NOT NULL, version INTEGER NOT NULL, payload_json TEXT NOT NULL,
          status TEXT NOT NULL, digest TEXT NOT NULL, created_at TEXT NOT NULL,
          PRIMARY KEY(genome_id, version)
        );
        CREATE TABLE IF NOT EXISTS csg_verifications(
          id TEXT PRIMARY KEY, genome_id TEXT NOT NULL, version INTEGER NOT NULL,
          verifier_id TEXT NOT NULL, genome_digest TEXT NOT NULL, evidence_digest TEXT NOT NULL,
          tests_passed INTEGER NOT NULL, independent INTEGER NOT NULL, created_at TEXT NOT NULL,
          FOREIGN KEY(genome_id, version) REFERENCES csg(genome_id, version)
        );
        """)
        verification_columns = {
            row["name"] for row in c.execute("PRAGMA table_info(csg_verifications)")
        }
        if "genome_digest" not in verification_columns:
            # Legacy verification records remain unbound and cannot promote a genome.
            c.execute(
                "ALTER TABLE csg_verifications "
                "ADD COLUMN genome_digest TEXT NOT NULL DEFAULT ''"
            )


@app.on_event("startup")
def startup() -> None:
    init_db()


class SessionCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    objective: str = Field(min_length=1, max_length=10000)


class EvidenceCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kind: str = Field(pattern="^(OBSERVATION|HYPOTHESIS|COUNTEREXAMPLE|EXPERIMENT_RESULT|MECHANISM)$")
    claim: str = Field(min_length=1, max_length=10000)
    source: str = Field(default="", max_length=4000)
    confidence: str = Field(default="UNASSESSED", pattern="^(UNASSESSED|LOW|MEDIUM|HIGH)$")
    provenance: dict[str, Any] = Field(default_factory=dict)


class ResearchRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=MAX_PROMPT_CHARS)
    session_id: str | None = None


class MathComputeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    task_type: str = Field(min_length=1, max_length=100)
    payload: dict[str, Any] = Field(default_factory=dict)


class CSGVerification(BaseModel):
    model_config = ConfigDict(extra="forbid")
    verifier_id: str = Field(min_length=3, max_length=200)
    genome_digest: str = Field(pattern="^[a-fA-F0-9]{64}$")
    evidence_digest: str = Field(pattern="^[a-fA-F0-9]{64}$")
    tests_passed: bool


class CSGCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    genome_id: str = Field(min_length=3, max_length=100)
    version: int = Field(ge=1)
    name: str = Field(min_length=1, max_length=200)
    domain: str = Field(min_length=1, max_length=100)
    description: str = Field(min_length=1, max_length=10000)
    procedure: list[dict[str, Any]] = Field(default_factory=list)
    preconditions: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    invariants: list[str] = Field(default_factory=list)
    postconditions: list[str] = Field(default_factory=list)
    valid_conditions: list[str] = Field(default_factory=list)
    invalid_conditions: list[str] = Field(default_factory=list)
    known_boundaries: list[str] = Field(default_factory=list)
    counterexamples: list[str] = Field(default_factory=list)


def provider_ready() -> bool:
    if not (MODEL_ENDPOINT and MODEL_NAME):
        return False
    # Hosted OpenAI-compatible providers such as OpenRouter require a server-side key.
    if "openrouter.ai" in MODEL_ENDPOINT.lower() and not MODEL_API_KEY:
        return False
    return True


def call_model(prompt: str, history: list[dict[str, str]]) -> str:
    if not provider_ready():
        raise HTTPException(
            status_code=503,
            detail="Research model is not configured. Set PROMETHEUS_MODEL_ENDPOINT and PROMETHEUS_MODEL on the backend.",
        )
    if not MODEL_ENDPOINT.startswith(("http://", "https://")):
        raise HTTPException(status_code=503, detail="Configured model endpoint must use HTTP or HTTPS.")
    messages = [{
        "role": "system",
        "content": (
            "You are PROMETHEUS, a scientific research assistant. Separate observations, "
            "hypotheses, inferences and verified results. Cite sources when actually available. "
            "Do not invent citations, experiments, tool execution or verification. State uncertainty, "
            "limitations and plausible counterarguments. Propose falsification tests for important claims."
        ),
    }]
    messages.extend(history[-12:])
    messages.append({"role": "user", "content": prompt})
    body = json.dumps({
        "model": MODEL_NAME, "messages": messages, "temperature": 0.2,
    }).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if MODEL_API_KEY:
        headers["Authorization"] = f"Bearer {MODEL_API_KEY}"
    if "openrouter.ai" in MODEL_ENDPOINT.lower():
        headers["HTTP-Referer"] = "https://m92523253-svg.github.io/AGI-x/"
        headers["X-Title"] = "AGI-XAT PROMETHEUS Research Assistant"
    request = Request(MODEL_ENDPOINT, data=body, headers=headers, method="POST")
    try:
        with urlopen(request, timeout=MODEL_TIMEOUT) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        if exc.code in (401, 403):
            detail = "Model provider authentication failed. Check the server-side PROMETHEUS_API_KEY."
        elif exc.code == 429:
            detail = "Model provider rate limit or free-tier quota reached. Retry later or select another model."
        else:
            detail = f"Model provider returned HTTP {exc.code}."
        raise HTTPException(status_code=502, detail=detail) from exc
    except (URLError, TimeoutError, OSError) as exc:
        raise HTTPException(status_code=502, detail=f"Model provider connection failed: {exc}") from exc
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=502, detail="Model provider returned invalid JSON.") from exc
    try:
        answer = payload["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise HTTPException(status_code=502, detail="Unsupported model response schema; expected OpenAI-compatible chat completions.") from exc
    if not isinstance(answer, str) or not answer.strip():
        raise HTTPException(status_code=502, detail="Model provider returned an empty answer.")
    return answer.strip()


@app.get("/")
def root() -> dict[str, str]:
    return {"service": "PROMETHEUS", "version": "2.0.0", "status": "online"}


@app.get("/health")
def health() -> dict[str, str]:
    try:
        init_db()
        with connect() as c:
            c.execute("SELECT 1").fetchone()
        return {"status": "ok", "database": "ok", "service": "PROMETHEUS"}
    except sqlite3.Error as exc:
        raise HTTPException(status_code=503, detail=f"Database unavailable: {exc}") from exc


@app.get("/ready")
def ready() -> dict[str, Any]:
    missing = []
    if not MODEL_ENDPOINT:
        missing.append("PROMETHEUS_MODEL_ENDPOINT")
    if not MODEL_NAME:
        missing.append("PROMETHEUS_MODEL")
    if "openrouter.ai" in MODEL_ENDPOINT.lower() and not MODEL_API_KEY:
        missing.append("PROMETHEUS_API_KEY")
    configured = provider_ready()
    return {
        "ready": configured,
        "provider_configured": configured,
        "model": MODEL_NAME or None,
        "provider": "openrouter" if "openrouter.ai" in MODEL_ENDPOINT.lower() else "openai-compatible",
        "missing_configuration": missing,
        "database": "sqlite",
        "message": "Ready" if configured else "Database is available; add the missing server-side provider settings: " + ", ".join(missing),
    }


@app.post("/sessions", status_code=201)
def create_session(x: SessionCreate) -> dict[str, Any]:
    sid, timestamp = str(uuid.uuid4()), now()
    with connect() as c:
        c.execute(
            "INSERT INTO sessions VALUES(?,?,?,?,?,?)",
            (sid, x.title, x.objective, "ACTIVE", timestamp, timestamp),
        )
    return {"id": sid, "title": x.title, "objective": x.objective, "status": "ACTIVE", "created_at": timestamp}


@app.get("/sessions")
def list_sessions() -> list[dict[str, Any]]:
    with connect() as c:
        return [dict(row) for row in c.execute("SELECT * FROM sessions ORDER BY updated_at DESC")]


@app.get("/sessions/{sid}")
def get_session(sid: str) -> dict[str, Any]:
    with connect() as c:
        row = c.execute("SELECT * FROM sessions WHERE id=?", (sid,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return dict(row)


@app.get("/sessions/{sid}/messages")
def get_messages(sid: str) -> list[dict[str, Any]]:
    with connect() as c:
        if not c.execute("SELECT 1 FROM sessions WHERE id=?", (sid,)).fetchone():
            raise HTTPException(status_code=404, detail="Session not found")
        return [dict(row) for row in c.execute(
            "SELECT id,role,content,model,created_at FROM messages WHERE session_id=? ORDER BY created_at",
            (sid,),
        )]



@app.get("/compute/capabilities")
def math_capabilities() -> dict[str, Any]:
    return {"engine": "deterministic", "model_required": False, "capabilities": list(MATH_CAPABILITIES)}


@app.post("/compute")
def compute_math(x: MathComputeRequest) -> dict[str, Any]:
    mode = os.getenv("PROMETHEUS_MODEL_MODE", "disabled")
    try:
        result = MATH_ROUTER.route(x.task_type, x.payload, model_mode=mode)
    except (TypeError, ValueError, ZeroDivisionError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if result.status is RouteStatus.UNSUPPORTED:
        raise HTTPException(status_code=422, detail=result.reason)
    if result.status is not RouteStatus.COMPLETED:
        raise HTTPException(status_code=503, detail=result.reason)
    return {
        "status": result.status.value,
        "engine": result.engine,
        "task_type": x.task_type,
        "value": result.value,
        "evidence": result.evidence.value,
        "provider_used": result.provider_used,
        "elapsed_seconds": result.elapsed_seconds,
    }


@app.post("/ask")
@app.post("/api/v1/research")
def ask(x: ResearchRequest) -> dict[str, Any]:
    history: list[dict[str, str]] = []
    if x.session_id:
        with connect() as c:
            if not c.execute("SELECT 1 FROM sessions WHERE id=?", (x.session_id,)).fetchone():
                raise HTTPException(status_code=404, detail="Session not found")
            rows = c.execute(
                "SELECT role,content FROM messages WHERE session_id=? ORDER BY created_at DESC LIMIT 12",
                (x.session_id,),
            ).fetchall()
            history = [{"role": row["role"], "content": row["content"]} for row in reversed(rows)]
    answer = call_model(x.prompt, history)
    timestamp = now()
    if x.session_id:
        with connect() as c:
            c.execute("INSERT INTO messages VALUES(?,?,?,?,?,?)",
                      (str(uuid.uuid4()), x.session_id, "user", x.prompt, None, timestamp))
            c.execute("INSERT INTO messages VALUES(?,?,?,?,?,?)",
                      (str(uuid.uuid4()), x.session_id, "assistant", answer, MODEL_NAME, timestamp))
            c.execute("UPDATE sessions SET updated_at=? WHERE id=?", (timestamp, x.session_id))
    return {
        "answer": answer,
        "model": MODEL_NAME,
        "evidence_status": "MODEL_GENERATED_NOT_INDEPENDENTLY_VERIFIED",
        "session_id": x.session_id,
        "created_at": timestamp,
    }


@app.post("/sessions/{sid}/evidence", status_code=201)
def add_evidence(sid: str, x: EvidenceCreate) -> dict[str, Any]:
    eid, timestamp = str(uuid.uuid4()), now()
    with connect() as c:
        if not c.execute("SELECT 1 FROM sessions WHERE id=?", (sid,)).fetchone():
            raise HTTPException(status_code=404, detail="Session not found")
        c.execute(
            "INSERT INTO evidence VALUES(?,?,?,?,?,?,?,?,?)",
            (eid, sid, x.kind, x.claim, x.source, x.confidence, "UNVERIFIED",
             json.dumps(x.provenance, sort_keys=True), timestamp),
        )
    return {"id": eid, "session_id": sid, "kind": x.kind, "claim": x.claim,
            "source": x.source, "confidence": x.confidence,
            "verification_status": "UNVERIFIED", "created_at": timestamp}


@app.get("/sessions/{sid}/evidence")
def get_evidence(sid: str) -> list[dict[str, Any]]:
    with connect() as c:
        if not c.execute("SELECT 1 FROM sessions WHERE id=?", (sid,)).fetchone():
            raise HTTPException(status_code=404, detail="Session not found")
        rows = c.execute("SELECT * FROM evidence WHERE session_id=? ORDER BY created_at", (sid,))
        return [dict(row) for row in rows]


def csg_digest(payload: dict[str, Any]) -> str:
    import hashlib
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


@app.post("/csg", status_code=201)
def create_csg(x: CSGCreate) -> dict[str, Any]:
    payload = x.model_dump()
    digest = csg_digest(payload)
    timestamp = now()
    with connect() as c:
        exists = c.execute(
            "SELECT 1 FROM csg WHERE genome_id=? AND version=?", (x.genome_id, x.version)
        ).fetchone()
        if exists:
            raise HTTPException(status_code=409, detail="CSG version already exists; versions are immutable.")
        if x.version > 1 and not c.execute(
            "SELECT 1 FROM csg WHERE genome_id=? AND version=?", (x.genome_id, x.version - 1)
        ).fetchone():
            raise HTTPException(status_code=409, detail="Previous CSG version must exist before adding a new version.")
        c.execute("INSERT INTO csg VALUES(?,?,?,?,?,?)",
                  (x.genome_id, x.version, json.dumps(payload, sort_keys=True), "DISCOVERED", digest, timestamp))
    return {"genome_id": x.genome_id, "version": x.version, "status": "DISCOVERED",
            "digest": digest, "created_at": timestamp}


@app.get("/csg")
def list_csg() -> list[dict[str, Any]]:
    with connect() as c:
        rows = c.execute("SELECT genome_id,version,status,digest,created_at FROM csg ORDER BY genome_id,version")
        return [dict(row) for row in rows]


@app.get("/csg/{genome_id}/{version}")
def get_csg(genome_id: str, version: int) -> dict[str, Any]:
    with connect() as c:
        row = c.execute("SELECT * FROM csg WHERE genome_id=? AND version=?", (genome_id, version)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="CSG version not found")
    result = dict(row)
    result["payload"] = json.loads(result.pop("payload_json"))
    return result


@app.post("/csg/{genome_id}/{version}/verification", status_code=201)
def record_csg_verification(
    genome_id: str, version: int, x: CSGVerification,
    verifier_authorization: str | None = Header(default=None, alias="X-PROMETHEUS-VERIFIER-TOKEN"),
) -> dict[str, Any]:
    if not VERIFIER_TOKEN or not verifier_authorization or not hmac.compare_digest(
        verifier_authorization, f"Bearer {VERIFIER_TOKEN}"
    ):
        raise HTTPException(status_code=401, detail="Authenticated verifier credentials are required.")
    if x.verifier_id not in TRUSTED_VERIFIERS:
        raise HTTPException(status_code=403, detail="Verifier is not in the server-side trusted verifier registry.")
    verification_id, timestamp = str(uuid.uuid4()), now()
    with connect() as c:
        genome = c.execute(
            "SELECT status, digest FROM csg WHERE genome_id=? AND version=?", (genome_id, version)
        ).fetchone()
        if genome is None:
            raise HTTPException(status_code=404, detail="CSG version not found")
        if genome["status"] != "TESTED":
            raise HTTPException(status_code=409, detail="Independent verification can only be recorded after the CSG reaches TESTED.")
        if not hmac.compare_digest(x.genome_digest.lower(), genome["digest"].lower()):
            raise HTTPException(
                status_code=409,
                detail="Verification evidence is bound to a different CSG payload digest.",
            )
        c.execute(
            "INSERT INTO csg_verifications "
            "(id, genome_id, version, verifier_id, genome_digest, evidence_digest, "
            "tests_passed, independent, created_at) VALUES(?,?,?,?,?,?,?,?,?)",
            (
                verification_id, genome_id, version, x.verifier_id,
                x.genome_digest.lower(), x.evidence_digest.lower(),
                int(x.tests_passed), 1, timestamp,
            ),
        )
    return {"verification_id": verification_id, "genome_id": genome_id, "version": version,
            "independent": True, "tests_passed": x.tests_passed, "created_at": timestamp}


@app.post("/csg/{genome_id}/{version}/transition")
def transition_csg(genome_id: str, version: int, target: str = Query(...)):
    allowed = {
        "DISCOVERED": "COMPILED",
        "COMPILED": "TESTED",
        "TESTED": "VERIFIED",
        "VERIFIED": "STORED",
        "STORED": "REUSED",
    }
    with connect() as c:
        row = c.execute("SELECT status FROM csg WHERE genome_id=? AND version=?", (genome_id, version)).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="CSG version not found")
        current = row["status"]
        if allowed.get(current) != target:
            raise HTTPException(status_code=409, detail=f"Invalid CSG transition: {current} -> {target}")
        if target == "VERIFIED":
            proof = c.execute(
                "SELECT 1 FROM csg_verifications v "
                "JOIN csg g ON g.genome_id=v.genome_id AND g.version=v.version "
                "WHERE v.genome_id=? AND v.version=? AND v.independent=1 "
                "AND v.tests_passed=1 AND v.genome_digest=g.digest LIMIT 1",
                (genome_id, version),
            ).fetchone()
            if proof is None:
                raise HTTPException(status_code=409, detail="Independent passing verification evidence is required before VERIFIED.")
        c.execute("UPDATE csg SET status=? WHERE genome_id=? AND version=?", (target, genome_id, version))
    return {"genome_id": genome_id, "version": version, "previous_status": current, "status": target}
