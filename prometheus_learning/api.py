"""Authenticated HTTP interface for persistent rational mechanism learning."""
from __future__ import annotations

import os
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from .mechanisms import RationalExpression, RationalInputBound, RationalMechanism
from .registry import RationalGenomeRegistry
from .synthesis import synthesize_affine_mechanism

router = APIRouter(prefix="/learning", tags=["persistent-mathematical-learning"])


class MechanismCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mechanism_id: str = Field(min_length=1, max_length=32, pattern="^[a-z][a-z0-9_]{0,31}$")
    inputs: list[str] = Field(min_length=1, max_length=64)
    outputs: dict[str, dict[str, Any]] = Field(min_length=1, max_length=32)
    bounds: list[dict[str, str]] = Field(default_factory=list, max_length=64)
    assumptions: list[str] = Field(default_factory=list, max_length=64)
    invariants: list[str] = Field(default_factory=list, max_length=64)
    failure_boundaries: list[str] = Field(default_factory=list, max_length=64)
    counterexamples: list[dict[str, str]] = Field(default_factory=list, max_length=64)
    provenance: dict[str, str] = Field(min_length=1, max_length=32)


class MechanismExecute(BaseModel):
    model_config = ConfigDict(extra="forbid")
    inputs: dict[str, Any]


class AffineSynthesisRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mechanism_id: str = Field(min_length=1, max_length=32, pattern="^[a-z][a-z0-9_]{0,31}$")
    samples: list[dict[str, Any]] = Field(min_length=3, max_length=256)
    input_name: str = Field(default="x", min_length=1, max_length=32)
    output_name: str = Field(default="y", min_length=1, max_length=32)
    provenance: dict[str, str] = Field(default_factory=dict, max_length=32)


class ValidationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    heldout_cases: list[dict[str, Any]] = Field(min_length=1, max_length=256)
    falsification_cases: list[dict[str, Any]] = Field(min_length=1, max_length=256)


class RetireRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reason: str = Field(min_length=1, max_length=2000)


def _expr(data: dict[str, Any], *, depth: int = 1, budget: list[int] | None = None) -> RationalExpression:
    budget = budget if budget is not None else [0]
    budget[0] += 1
    if budget[0] > 256 or depth > 32:
        raise ValueError("expression exceeds API AST resource limits")
    if not isinstance(data, dict) or set(data) - {"op", "value", "left", "right"}:
        raise ValueError("expression must be a typed AST object")
    return RationalExpression(
        op=data.get("op"),
        value=data.get("value"),
        left=_expr(data["left"], depth=depth + 1, budget=budget) if data.get("left") is not None else None,
        right=_expr(data["right"], depth=depth + 1, budget=budget) if data.get("right") is not None else None,
    )


def _registry() -> RationalGenomeRegistry:
    return RationalGenomeRegistry(os.getenv("PROMETHEUS_DB", "prometheus.sqlite3"))


@router.post("/mechanisms", status_code=201)
def create_mechanism(request: MechanismCreate) -> dict[str, Any]:
    registry = _registry()
    try:
        mechanism = RationalMechanism(
            mechanism_id=request.mechanism_id,
            inputs=tuple(request.inputs),
            outputs={name: _expr(expr) for name, expr in request.outputs.items()},
            bounds=tuple(RationalInputBound(**item) for item in request.bounds),
            assumptions=tuple(request.assumptions),
            invariants=tuple(request.invariants),
            failure_boundaries=tuple(request.failure_boundaries),
            counterexamples=tuple(request.counterexamples),
            provenance=request.provenance,
        )
        digest = registry.register(mechanism)
        return {"mechanism_id": mechanism.mechanism_id, "version": 1, "status": "CANDIDATE", "mechanism_digest": digest}
    except (TypeError, ValueError, KeyError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    finally:
        registry.close()


@router.post("/synthesize/affine", status_code=201)
def synthesize_affine(request: AffineSynthesisRequest) -> dict[str, Any]:
    registry = _registry()
    try:
        result = synthesize_affine_mechanism(
            request.mechanism_id, request.samples,
            input_name=request.input_name, output_name=request.output_name,
            provenance=request.provenance,
        )
        digest = registry.register(result.mechanism)
        return {
            "mechanism_id": result.mechanism.mechanism_id, "version": 1,
            "status": "CANDIDATE", "mechanism_digest": digest,
            "slope": result.slope, "intercept": result.intercept,
            "sample_count": result.sample_count, "sample_digest": result.sample_digest,
            "next_gate": "held-out and falsification validation before reuse",
        }
    except (TypeError, ValueError, KeyError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    finally:
        registry.close()


@router.get("/mechanisms")
def list_mechanisms() -> list[dict[str, Any]]:
    registry = _registry()
    try:
        return registry.list()
    finally:
        registry.close()


@router.get("/mechanisms/{mechanism_id}")
def get_mechanism(mechanism_id: str) -> dict[str, Any]:
    registry = _registry()
    try:
        result = registry.get(mechanism_id)
        if result is None:
            raise HTTPException(status_code=404, detail="Mechanism not found")
        return result
    finally:
        registry.close()


@router.post("/mechanisms/{mechanism_id}/execute")
def execute_mechanism(mechanism_id: str, request: MechanismExecute) -> dict[str, Any]:
    registry = _registry()
    try:
        result = registry.execute(mechanism_id, request.inputs)
        return {"mechanism_id": mechanism_id, "status": "VALIDATED", "outputs": result, "evidence": "DETERMINISTIC_EXECUTION"}
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Mechanism not found") from exc
    except (TypeError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    finally:
        registry.close()


@router.post("/mechanisms/{mechanism_id}/retire")
def retire_mechanism(mechanism_id: str, request: RetireRequest) -> dict[str, Any]:
    registry = _registry()
    try:
        result = registry.retire(mechanism_id, request.reason)
        return {
            "mechanism_id": mechanism_id, "version": result["version"],
            "status": result["status"], "record_digest": result["record_digest"],
        }
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Mechanism not found") from exc
    except (TypeError, ValueError) as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    finally:
        registry.close()


@router.post("/mechanisms/{mechanism_id}/validate")
def validate_mechanism(mechanism_id: str, request: ValidationRequest) -> dict[str, Any]:
    registry = _registry()
    try:
        report = registry.validate(mechanism_id, request.heldout_cases, request.falsification_cases)
        return {
            "mechanism_id": report.mechanism_id, "version": report.version,
            "status": report.status.value, "passed_cases": report.passed_cases,
            "total_cases": report.total_cases, "falsification_cases": report.falsification_cases,
            "evidence_digest": report.evidence_digest, "failures": list(report.failures),
            "verification_scope": "LOCAL_DETERMINISTIC_TEST_CORPUS_NOT_INDEPENDENT_ATTESTATION",
        }
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Mechanism not found") from exc
    except (TypeError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    finally:
        registry.close()

class CSGImportRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    genome_id: str = Field(min_length=1, max_length=128)
    version: int | None = Field(default=None, ge=1)


@router.post("/import-csg")
def import_csg(request: CSGImportRequest) -> dict[str, Any]:
    from .csg_bridge import import_verified_csg_genome
    source_db = os.getenv("PROMETHEUS_CSG_DB", os.getenv("PROMETHEUS_DB", "prometheus.sqlite3"))
    target_db = os.getenv("PROMETHEUS_DB", "prometheus.sqlite3")
    try:
        receipt = import_verified_csg_genome(source_db, target_db, request.genome_id, request.version)
        return {
            "source_genome_id": receipt.source_genome_id,
            "source_version": receipt.source_version,
            "source_mechanism_digest": receipt.source_mechanism_digest,
            "target_mechanism_id": receipt.target_mechanism_id,
            "target_version": receipt.target_version,
            "target_status": receipt.target_status,
            "target_digest": receipt.target_digest,
            "source_verification_digest": receipt.source_verification_digest,
            "next_gate": "run independent exact-rational held-out and falsification validation",
        }
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except (TypeError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


class SwarmClaimRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    worker_id: str = Field(min_length=1, max_length=200)
    worker_token: str = Field(min_length=16, max_length=512)


class SwarmSettleRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    worker_id: str = Field(min_length=1, max_length=200)
    worker_token: str = Field(min_length=16, max_length=512)
    state: str = Field(pattern="^(implemented|tested|blocked|failed)$")
    result: dict[str, Any] = Field(default_factory=dict)
    evidence_refs: list[str] = Field(default_factory=list, max_length=128)
    error: str | None = Field(default=None, max_length=2000)
    retryable: bool = False


class SwarmReviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reviewer_id: str = Field(min_length=1, max_length=200)
    reviewer_token: str = Field(min_length=16, max_length=512)
    evidence_refs: list[str] = Field(min_length=1, max_length=128)
    passed: bool
    detail: str = Field(default="", max_length=2000)


class SwarmIntegrationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    integrator_id: str = Field(min_length=1, max_length=200)
    integrator_token: str = Field(min_length=16, max_length=512)
    evidence_refs: list[str] = Field(min_length=1, max_length=128)


class SwarmAcceptanceRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    approver_id: str = Field(min_length=1, max_length=200)
    approver_token: str = Field(min_length=16, max_length=512)
    approval_ref: str = Field(min_length=1, max_length=1000)


def _authorize_swarm_actor(actor_id: str, token: str) -> None:
    import hmac
    import json
    raw = os.getenv("PROMETHEUS_SWARM_ACTOR_TOKENS", "")
    if not raw:
        raise HTTPException(status_code=503, detail="Swarm actor credentials are not configured")
    try:
        credentials = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=503, detail="Swarm actor credential map is invalid") from exc
    expected = credentials.get(actor_id) if isinstance(credentials, dict) else None
    if not isinstance(expected, str) or not hmac.compare_digest(expected, token):
        raise HTTPException(status_code=403, detail="Invalid swarm actor credentials")


def _swarm_ledger():
    from agix_xat.prometheus.swarm import SQLiteSwarmLedger
    return SQLiteSwarmLedger(os.getenv("PROMETHEUS_SWARM_DB", os.getenv("PROMETHEUS_DB", "prometheus.sqlite3")))


def _swarm_task_dict(task) -> dict[str, Any]:
    return {
        "task_id": task.task_id, "role": task.role.value, "objective": task.objective,
        "dependencies": list(task.dependencies), "payload": dict(task.payload),
        "state": task.state.value, "attempts": task.attempts, "max_attempts": task.max_attempts,
        "assigned_worker": task.assigned_worker, "result": dict(task.result),
        "evidence_refs": list(task.evidence_refs), "error": task.error,
    }


@router.post("/swarm/seed", status_code=201)
def seed_swarm() -> dict[str, Any]:
    from agix_xat.prometheus.swarm import seed_default_prometheus_tasks
    ledger = _swarm_ledger()
    try:
        created = seed_default_prometheus_tasks(ledger)
        return {"created": created, "tasks": len(ledger.list()), "roles": 15}
    finally:
        ledger.close()


@router.get("/swarm/tasks")
def list_swarm_tasks() -> list[dict[str, Any]]:
    ledger = _swarm_ledger()
    try:
        return [_swarm_task_dict(task) for task in ledger.list()]
    finally:
        ledger.close()


@router.get("/swarm/ready")
def ready_swarm_tasks(role: str | None = None) -> list[dict[str, Any]]:
    from agix_xat.prometheus.swarm import AgentRole
    ledger = _swarm_ledger()
    try:
        selected = AgentRole(role) if role else None
        return [_swarm_task_dict(task) for task in ledger.ready(selected)]
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    finally:
        ledger.close()


@router.get("/swarm/events")
def swarm_events(task_id: str | None = None) -> list[dict[str, Any]]:
    ledger = _swarm_ledger()
    try:
        return list(ledger.events(task_id))
    finally:
        ledger.close()


@router.post("/swarm/tasks/{task_id}/claim")
def claim_swarm_task(task_id: str, request: SwarmClaimRequest) -> dict[str, Any]:
    _authorize_swarm_actor(request.worker_id, request.worker_token)
    ledger = _swarm_ledger()
    try:
        return _swarm_task_dict(ledger.claim(task_id, request.worker_id))
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Swarm task not found") from exc
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    finally:
        ledger.close()


@router.post("/swarm/tasks/{task_id}/settle")
def settle_swarm_task(task_id: str, request: SwarmSettleRequest) -> dict[str, Any]:
    _authorize_swarm_actor(request.worker_id, request.worker_token)
    from agix_xat.prometheus.swarm import TaskOutcome, TaskState
    ledger = _swarm_ledger()
    try:
        outcome = TaskOutcome(
            state=TaskState(request.state), worker_id=request.worker_id,
            result=request.result, evidence_refs=tuple(request.evidence_refs),
            error=request.error, retryable=request.retryable,
        )
        return _swarm_task_dict(ledger.settle(task_id, outcome))
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Swarm task not found") from exc
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    finally:
        ledger.close()


@router.post("/swarm/tasks/{task_id}/verify")
def verify_swarm_task(task_id: str, request: SwarmReviewRequest) -> dict[str, Any]:
    _authorize_swarm_actor(request.reviewer_id, request.reviewer_token)
    ledger = _swarm_ledger()
    try:
        return _swarm_task_dict(ledger.verify(
            task_id, reviewer_id=request.reviewer_id, evidence_refs=request.evidence_refs,
            passed=request.passed, detail=request.detail,
        ))
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Swarm task not found") from exc
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    finally:
        ledger.close()


@router.post("/swarm/tasks/{task_id}/integrate")
def integrate_swarm_task(task_id: str, request: SwarmIntegrationRequest) -> dict[str, Any]:
    _authorize_swarm_actor(request.integrator_id, request.integrator_token)
    ledger = _swarm_ledger()
    try:
        return _swarm_task_dict(ledger.mark_integrated(
            task_id, integrator_id=request.integrator_id, evidence_refs=request.evidence_refs,
        ))
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Swarm task not found") from exc
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    finally:
        ledger.close()


@router.post("/swarm/tasks/{task_id}/accept")
def accept_swarm_task(task_id: str, request: SwarmAcceptanceRequest) -> dict[str, Any]:
    _authorize_swarm_actor(request.approver_id, request.approver_token)
    ledger = _swarm_ledger()
    try:
        return _swarm_task_dict(ledger.accept(
            task_id, approver_id=request.approver_id, approval_ref=request.approval_ref,
        ))
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Swarm task not found") from exc
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    finally:
        ledger.close()
