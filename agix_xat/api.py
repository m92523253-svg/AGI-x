"""FastAPI routes for AGI-XAT with a durable asynchronous job interface."""
from __future__ import annotations

import hmac
import ipaddress
import logging
import os

from fastapi import APIRouter, Header, HTTPException, Request
from pydantic import BaseModel, Field

from .jobs import XATJobManager
from .campaign_worker import ResearchCampaignWorker
from .models import HypothesisStatus, ResearchHypothesis, XATRunRequest
from .kernel import CognitiveKernel
from .research import ResearchCampaignSpec, ResearchCoordinator
from .report import build_report
from .storage import XATStore
from .tasks import list_tasks


router = APIRouter(prefix="/api/xat", tags=["AGI-XAT"])
_store = XATStore(os.getenv("AGIX_XAT_DB_PATH", "./data/agix_xat.sqlite3"))
_adapter = None
_memory_manager = None
_configuration_status = "not_configured"
_logger = logging.getLogger("agix_xat")
_job_manager = XATJobManager(
    _store, lambda: _adapter, max_pending=20, max_attempts=2,
    memory_manager_getter=lambda: _memory_manager,
)
_campaign_worker = ResearchCampaignWorker(
    _store, lambda: _adapter, memory_manager_getter=lambda: _memory_manager,
)

class MemoryFactRequest(BaseModel):
    record_id: str = Field(min_length=1, max_length=200)
    claim_key: str = Field(min_length=1, max_length=300)
    claim_value: str = Field(min_length=1, max_length=1000)
    content: str = Field(min_length=1, max_length=20000)
    source: str = Field(min_length=1, max_length=500)
    source_ref: str | None = Field(default=None, max_length=2000)
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)
    evidence_refs: list[str] = Field(default_factory=list)


class MemoryVerificationRequest(BaseModel):
    verifier_id: str = Field(min_length=1, max_length=300)
    method: str = Field(min_length=1, max_length=1000)
    evidence_refs: list[str] = Field(min_length=1)
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)


class MemoryConflictResolutionRequest(BaseModel):
    winning_record_id: str = Field(min_length=1, max_length=200)
    verifier_id: str = Field(min_length=1, max_length=300)
    method: str = Field(min_length=1, max_length=1000)
    evidence_refs: list[str] = Field(min_length=1)


class MemoryProcedureRequest(BaseModel):
    record_id: str = Field(min_length=1, max_length=200)
    name: str = Field(min_length=1, max_length=300)
    strategy: str = Field(min_length=1, max_length=20000)
    preconditions: list[str] = Field(default_factory=list)
    expected_outcome: str = Field(default="", max_length=4000)
    successful: bool = False
    evidence_refs: list[str] = Field(default_factory=list)
    verifier_id: str | None = None
    verification_method: str | None = None
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)
    source: str = Field(default="AGI-XAT experiment", min_length=1, max_length=500)


class CreateHypothesisRequest(BaseModel):
    hypothesis_id: str = Field(min_length=1, max_length=200)
    workspace: str = Field(min_length=1, max_length=200)
    title: str = Field(min_length=1, max_length=500)
    statement: str = Field(min_length=1, max_length=10000)
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    evidence_refs: list[str] = Field(default_factory=list)
    related_run_ids: list[str] = Field(default_factory=list)
    related_task_ids: list[str] = Field(default_factory=list)
    next_action: str = Field(default="", max_length=4000)


class UpdateHypothesisRequest(BaseModel):
    workspace: str = Field(min_length=1, max_length=200)
    expected_revision: int = Field(ge=1)
    status: HypothesisStatus | None = None
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    next_action: str | None = Field(default=None, max_length=4000)
    evidence_refs: list[str] = Field(default_factory=list)
    related_run_ids: list[str] = Field(default_factory=list)
    related_task_ids: list[str] = Field(default_factory=list)
    actor: str = Field(default="system", min_length=1, max_length=300)
    note: str = Field(default="", max_length=4000)



def _authorize_api_request(provided_key: str | None, client_host: str | None = None) -> None:
    expected_key = os.getenv("AGIX_XAT_API_KEY", "")
    allow_local = os.getenv("AGIX_XAT_ALLOW_UNAUTHENTICATED", "false").strip().lower() == "true"
    if expected_key:
        if not provided_key or not hmac.compare_digest(provided_key, expected_key):
            raise HTTPException(status_code=401, detail="A valid X-AGIX-XAT-Key header is required")
        return
    is_loopback = False
    if allow_local and client_host:
        try:
            is_loopback = ipaddress.ip_address(client_host).is_loopback
        except ValueError:
            is_loopback = False
    if not is_loopback:
        raise HTTPException(
            status_code=503,
            detail="Configure AGIX_XAT_API_KEY; unauthenticated access is permitted only from loopback clients.",
        )


def configure_adapter(adapter, memory_manager=None) -> None:
    """Install the runtime adapter and its model-independent memory workspace."""
    global _adapter, _memory_manager, _configuration_status
    _adapter = adapter
    _memory_manager = memory_manager
    _configuration_status = "configured" if adapter is not None else "not_configured"


def get_memory_manager():
    """Return the configured persistent memory workspace, if enabled."""
    return _memory_manager


def configure_adapter_from_environment() -> bool:
    """Initialize durable memory independently, then optionally configure live inference."""
    global _adapter, _memory_manager, _configuration_status
    try:
        persistent_enabled = os.getenv(
            "AGIX_XAT_PERSISTENT_MEMORY_ENABLED", "true"
        ).strip().lower() == "true"
        memory_namespace_prefix = os.getenv("AGIX_XAT_MEMORY_NAMESPACE", "agix-xat").strip()
        memory_scope = os.getenv(
            "AGIX_XAT_MEMORY_SCOPE",
            "shared" if persistent_enabled else "session",
        ).strip().lower()
        if not persistent_enabled:
            memory_scope = "session"
        if memory_scope not in {"session", "shared"}:
            raise ValueError("AGIX_XAT_MEMORY_SCOPE must be 'session' or 'shared'")

        from .v2 import MemoryManager, SQLiteMemoryStore
        memory_store = (
            SQLiteMemoryStore(
                os.getenv("AGIX_XAT_MEMORY_DB_PATH", "./data/agix_xat_memory.sqlite3")
            ) if persistent_enabled else None
        )
        persistent_namespace = os.getenv(
            "AGIX_XAT_PERSISTENT_MEMORY_NAMESPACE",
            memory_namespace_prefix if memory_scope == "shared"
            else f"{memory_namespace_prefix}:workspace",
        ).strip()
        _memory_manager = (
            MemoryManager(memory_store, namespace=persistent_namespace)
            if memory_store is not None else None
        )
    except Exception as exc:
        _adapter = None
        _memory_manager = None
        _configuration_status = "configuration_error"
        _logger.error("AGI-XAT memory initialization failed (%s)", type(exc).__name__)
        return False

    provider = os.getenv("AGIX_XAT_MODEL_PROVIDER", "").strip().lower()
    if not provider:
        _adapter = None
        _configuration_status = "not_configured"
        return False
    model_name = os.getenv("AGIX_XAT_MODEL", "").strip()
    if not model_name:
        _adapter = None
        _configuration_status = "configuration_error"
        _logger.error("AGI-XAT model provider is set but AGIX_XAT_MODEL is missing")
        return False

    try:
        if provider == "ollama" and os.getenv("AGIX_XAT_USE_V2_ROUTER", "false").strip().lower() == "true":
            from .v2 import ModelRouter, OllamaProvider, ProviderRegistry, RoutingBudget
            timeout = max(5.0, min(float(os.getenv("AGIX_XAT_MODEL_TIMEOUT", "180")), 600.0))
            ollama = OllamaProvider(
                base_url=os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434"),
                model=model_name,
                timeout=timeout,
            )
            registry = ProviderRegistry()
            registry.register("primary", ollama)
            router = ModelRouter(
                registry,
                {"xat": ["primary"]},
                budget=RoutingBudget(
                    max_total_attempts=1,
                    max_attempts_per_provider=1,
                    max_elapsed_seconds=timeout,
                    retry_backoff_seconds=0.0,
                ),
            )
            from .runtime_adapter import AGIXRuntimeAdapter
            configure_adapter(AGIXRuntimeAdapter(
                router=router,
                route="xat",
                memory_store=memory_store,
                memory_namespace_prefix=memory_namespace_prefix,
                memory_namespace_scope=memory_scope,
            ), _memory_manager)
            return True
        elif provider == "ollama":
            from .ollama_adapter import OllamaFoundationModel
            model = OllamaFoundationModel(
                model=model_name,
                base_url=os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434"),
                timeout_seconds=float(os.getenv("AGIX_XAT_MODEL_TIMEOUT", "180")),
            )
        elif provider == "openai":
            from agix.models.adapters.openai import OpenAIAdapter
            key = os.getenv("OPENAI_API_KEY", "")
            if not key:
                raise RuntimeError("OPENAI_API_KEY is not configured")
            model = OpenAIAdapter(api_key=key, model=model_name)
        elif provider == "anthropic":
            from agix.models.adapters.anthropic import AnthropicAdapter
            key = os.getenv("ANTHROPIC_API_KEY", "")
            if not key:
                raise RuntimeError("ANTHROPIC_API_KEY is not configured")
            model = AnthropicAdapter(api_key=key, model=model_name)
        elif provider == "google":
            from agix.models.adapters.google import GoogleAdapter
            key = os.getenv("GOOGLE_API_KEY", "")
            if not key:
                raise RuntimeError("GOOGLE_API_KEY is not configured")
            model = GoogleAdapter(api_key=key, model=model_name)
        else:
            raise ValueError("AGIX_XAT_MODEL_PROVIDER must be ollama, openai, anthropic, or google")
        from .runtime_adapter import AGIXRuntimeAdapter
        configure_adapter(AGIXRuntimeAdapter(
            model,
            memory_store=memory_store,
            memory_namespace_prefix=memory_namespace_prefix,
            memory_namespace_scope=memory_scope,
        ), _memory_manager)
        return True
    except Exception as exc:
        _adapter = None
        _configuration_status = "configuration_error"
        _logger.error(
            "AGI-XAT runtime configuration failed (%s); details are intentionally not logged",
            type(exc).__name__,
        )
        return False


def get_adapter():
    """Return the configured adapter for CLI and service composition."""
    return _adapter


async def start_job_worker() -> None:
    await _job_manager.start()
    await _campaign_worker.start()


async def stop_job_worker() -> None:
    await _campaign_worker.stop()
    await _job_manager.stop()


@router.get("/runtime")
def get_runtime_status():
    return {
        "benchmark_id": "AGI-XAT",
        "version": "0.2.1",
        "runtime_status": _configuration_status,
        "adapter_configured": _adapter is not None,
        "adapter_id": getattr(_adapter, "adapter_id", None),
        "live_evaluation_enabled": _adapter is not None,
        "execution": "durable_sqlite_job_queue",
        "persistent_memory": {
            "enabled": _memory_manager is not None,
            "namespace": getattr(_memory_manager, "namespace", None),
            "model_independent": True,
        },
        "deployment": "independent",
    }


@router.get("/memory/search")
async def search_memory(http_request: Request, 
    q: str = "",
    kind: str | None = None,
    verification: str | None = None,
    limit: int = 20,
    x_agix_xat_key: str | None = Header(default=None, alias="X-AGIX-XAT-Key"),
):
    _authorize_api_request(x_agix_xat_key, http_request.client.host if http_request.client else None)
    if _memory_manager is None:
        raise HTTPException(status_code=503, detail="Persistent memory is not configured")
    from .v2 import MemoryKind, VerificationStatus
    try:
        kinds = [MemoryKind(kind)] if kind else []
        status = VerificationStatus(verification) if verification else None
        records = await _memory_manager.retrieve(
            q, kinds=kinds, limit=max(1, min(limit, 100)), verification=status
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {
        "namespace": _memory_manager.namespace,
        "count": len(records),
        "records": [{
            "record_id": item.record_id,
            "kind": item.kind.value,
            "content": item.content,
            "provenance": dict(item.provenance),
            "created_at": item.created_at.isoformat(),
            "confidence": item.confidence,
            "metadata": dict(item.metadata),
        } for item in records],
    }


@router.post("/memory/facts", status_code=201)
async def create_memory_fact(http_request: Request, 
    request: MemoryFactRequest,
    x_agix_xat_key: str | None = Header(default=None, alias="X-AGIX-XAT-Key"),
):
    _authorize_api_request(x_agix_xat_key, http_request.client.host if http_request.client else None)
    if _memory_manager is None:
        raise HTTPException(status_code=503, detail="Persistent memory is not configured")
    try:
        record_id = await _memory_manager.record_fact(**request.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"record_id": record_id, "verification_status": "unverified"}


@router.post("/memory/facts/{record_id}/verify")
async def verify_memory_fact(http_request: Request, 
    record_id: str,
    request: MemoryVerificationRequest,
    x_agix_xat_key: str | None = Header(default=None, alias="X-AGIX-XAT-Key"),
):
    _authorize_api_request(x_agix_xat_key, http_request.client.host if http_request.client else None)
    if _memory_manager is None:
        raise HTTPException(status_code=503, detail="Persistent memory is not configured")
    try:
        record = await _memory_manager.verify(record_id, **request.model_dump())
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Memory record not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return {
        "record_id": record.record_id,
        "verification_status": record.metadata.get("verification_status"),
        "verification": record.metadata.get("verification"),
    }


@router.post("/memory/conflicts/resolve")
async def resolve_memory_conflict(http_request: Request, 
    request: MemoryConflictResolutionRequest,
    x_agix_xat_key: str | None = Header(default=None, alias="X-AGIX-XAT-Key"),
):
    _authorize_api_request(x_agix_xat_key, http_request.client.host if http_request.client else None)
    if _memory_manager is None:
        raise HTTPException(status_code=503, detail="Persistent memory is not configured")
    try:
        records = await _memory_manager.resolve_conflict(**request.model_dump())
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Winning memory record not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return {"resolved_records": [{
        "record_id": item.record_id,
        "verification_status": item.metadata.get("verification_status"),
    } for item in records]}


@router.post("/memory/procedures", status_code=201)
async def create_memory_procedure(http_request: Request, 
    request: MemoryProcedureRequest,
    x_agix_xat_key: str | None = Header(default=None, alias="X-AGIX-XAT-Key"),
):
    _authorize_api_request(x_agix_xat_key, http_request.client.host if http_request.client else None)
    if _memory_manager is None:
        raise HTTPException(status_code=503, detail="Persistent memory is not configured")
    try:
        record_id = await _memory_manager.record_procedure(**request.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    record = await _memory_manager.store.get(_memory_manager.namespace, record_id)
    return {
        "record_id": record_id,
        "verification_status": record.metadata.get("verification_status") if record else None,
    }



@router.get("/research/hypotheses")
def list_research_hypotheses(http_request: Request, 
    workspace: str,
    status: str | None = None,
    limit: int = 100,
    x_agix_xat_key: str | None = Header(default=None, alias="X-AGIX-XAT-Key"),
):
    _authorize_api_request(x_agix_xat_key, http_request.client.host if http_request.client else None)
    try:
        statuses = [HypothesisStatus(status)] if status else None
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Unknown hypothesis status") from exc
    records = _store.list_hypotheses(
        workspace, statuses=statuses, limit=max(1, min(limit, 500))
    )
    return {"workspace": workspace, "hypotheses": [
        item.model_dump(mode="json") for item in records
    ]}


@router.post("/research/hypotheses", status_code=201)
def create_research_hypothesis(http_request: Request, 
    request: CreateHypothesisRequest,
    x_agix_xat_key: str | None = Header(default=None, alias="X-AGIX-XAT-Key"),
):
    _authorize_api_request(x_agix_xat_key, http_request.client.host if http_request.client else None)
    hypothesis = ResearchHypothesis(**request.model_dump())
    try:
        created = _store.create_hypothesis(hypothesis, actor="api", note="created_via_api")
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return created.model_dump(mode="json")


@router.get("/research/hypotheses/{hypothesis_id}")
def get_research_hypothesis(http_request: Request, 
    hypothesis_id: str,
    workspace: str,
    x_agix_xat_key: str | None = Header(default=None, alias="X-AGIX-XAT-Key"),
):
    _authorize_api_request(x_agix_xat_key, http_request.client.host if http_request.client else None)
    record = _store.get_hypothesis(hypothesis_id, workspace=workspace)
    if record is None:
        raise HTTPException(status_code=404, detail="Research hypothesis not found")
    return record.model_dump(mode="json")


@router.patch("/research/hypotheses/{hypothesis_id}")
def update_research_hypothesis(http_request: Request, 
    hypothesis_id: str,
    request: UpdateHypothesisRequest,
    x_agix_xat_key: str | None = Header(default=None, alias="X-AGIX-XAT-Key"),
):
    _authorize_api_request(x_agix_xat_key, http_request.client.host if http_request.client else None)
    values = request.model_dump()
    workspace = values.pop("workspace")
    try:
        updated = _store.update_hypothesis(
            hypothesis_id, workspace, **values
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Research hypothesis not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return updated.model_dump(mode="json")


@router.get("/research/hypotheses/{hypothesis_id}/events")
def get_research_hypothesis_events(http_request: Request, 
    hypothesis_id: str,
    workspace: str,
    x_agix_xat_key: str | None = Header(default=None, alias="X-AGIX-XAT-Key"),
):
    _authorize_api_request(x_agix_xat_key, http_request.client.host if http_request.client else None)
    if _store.get_hypothesis(hypothesis_id, workspace=workspace) is None:
        raise HTTPException(status_code=404, detail="Research hypothesis not found")
    return {
        "hypothesis_id": hypothesis_id,
        "events": _store.list_hypothesis_events(hypothesis_id, workspace=workspace),
    }



@router.get("/learning/experiments")
def list_learning_experiments(http_request: Request, 
    limit: int = 50,
    x_agix_xat_key: str | None = Header(default=None, alias="X-AGIX-XAT-Key"),
):
    _authorize_api_request(x_agix_xat_key, http_request.client.host if http_request.client else None)
    return {"experiments": _store.list_improvement_experiments(limit=limit)}


@router.get("/learning/experiments/{experiment_id}")
def get_learning_experiment(http_request: Request, 
    experiment_id: str,
    x_agix_xat_key: str | None = Header(default=None, alias="X-AGIX-XAT-Key"),
):
    _authorize_api_request(x_agix_xat_key, http_request.client.host if http_request.client else None)
    result = _store.get_improvement_experiment(experiment_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Learning experiment not found")
    return result



@router.get("/metacognition/runs/{run_id}")
def get_metacognitive_report(http_request: Request, 
    run_id: str,
    x_agix_xat_key: str | None = Header(default=None, alias="X-AGIX-XAT-Key"),
):
    _authorize_api_request(x_agix_xat_key, http_request.client.host if http_request.client else None)
    result = _store.get_metacognitive_report(run_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Metacognitive report not found")
    return result



@router.post("/research/campaigns", status_code=201)
def create_research_campaign(http_request: Request, 
    request: ResearchCampaignSpec,
    x_agix_xat_key: str | None = Header(default=None, alias="X-AGIX-XAT-Key"),
):
    _authorize_api_request(x_agix_xat_key, http_request.client.host if http_request.client else None)
    coordinator = ResearchCoordinator(
        _store, CognitiveKernel(_store, memory_manager=_memory_manager)
    )
    try:
        campaign = coordinator.create(request, actor="api")
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return campaign.model_dump(mode="json")


@router.get("/research/campaigns")
def list_research_campaigns(http_request: Request, 
    workspace: str,
    limit: int = 50,
    x_agix_xat_key: str | None = Header(default=None, alias="X-AGIX-XAT-Key"),
):
    _authorize_api_request(x_agix_xat_key, http_request.client.host if http_request.client else None)
    coordinator = ResearchCoordinator(
        _store, CognitiveKernel(_store, memory_manager=_memory_manager)
    )
    return {
        "workspace": workspace,
        "campaigns": [
            item.model_dump(mode="json")
            for item in coordinator.list(workspace, limit=limit)
        ],
    }


@router.post("/research/campaigns/{campaign_id}/activate")
def activate_research_campaign(http_request: Request, 
    campaign_id: str,
    workspace: str,
    x_agix_xat_key: str | None = Header(default=None, alias="X-AGIX-XAT-Key"),
):
    _authorize_api_request(x_agix_xat_key, http_request.client.host if http_request.client else None)
    coordinator = ResearchCoordinator(
        _store, CognitiveKernel(_store, memory_manager=_memory_manager)
    )
    try:
        campaign = coordinator.activate(campaign_id, workspace=workspace, actor="api")
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Research campaign not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return campaign.model_dump(mode="json")


@router.get("/research/campaigns/{campaign_id}/activities")
def get_research_campaign_activities(http_request: Request, 
    campaign_id: str,
    workspace: str,
    x_agix_xat_key: str | None = Header(default=None, alias="X-AGIX-XAT-Key"),
):
    _authorize_api_request(x_agix_xat_key, http_request.client.host if http_request.client else None)
    if _store.get_campaign(campaign_id, workspace=workspace) is None:
        raise HTTPException(status_code=404, detail="Research campaign not found")
    return {
        "campaign_id": campaign_id,
        "activities": _store.list_campaign_activities(campaign_id, workspace=workspace),
    }


@router.get("/research/campaigns/{campaign_id}")
def get_research_campaign(http_request: Request, 
    campaign_id: str,
    workspace: str,
    x_agix_xat_key: str | None = Header(default=None, alias="X-AGIX-XAT-Key"),
):
    _authorize_api_request(x_agix_xat_key, http_request.client.host if http_request.client else None)
    coordinator = ResearchCoordinator(
        _store, CognitiveKernel(_store, memory_manager=_memory_manager)
    )
    campaign = coordinator.get(campaign_id, workspace=workspace)
    if campaign is None:
        raise HTTPException(status_code=404, detail="Research campaign not found")
    return campaign.model_dump(mode="json")


@router.post("/research/campaigns/{campaign_id}/advance")
async def advance_research_campaign(http_request: Request, 
    campaign_id: str,
    workspace: str,
    x_agix_xat_key: str | None = Header(default=None, alias="X-AGIX-XAT-Key"),
):
    _authorize_api_request(x_agix_xat_key, http_request.client.host if http_request.client else None)
    adapter = get_adapter()
    if adapter is None:
        raise HTTPException(status_code=503, detail="No model provider is configured")
    coordinator = ResearchCoordinator(
        _store, CognitiveKernel(_store, memory_manager=_memory_manager)
    )
    try:
        result = await coordinator.advance(
            campaign_id, adapter, workspace=workspace
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Research campaign not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return result.model_dump(mode="json")


@router.post("/research/campaigns/{campaign_id}/pause")
def pause_research_campaign(http_request: Request, 
    campaign_id: str,
    workspace: str,
    x_agix_xat_key: str | None = Header(default=None, alias="X-AGIX-XAT-Key"),
):
    _authorize_api_request(x_agix_xat_key, http_request.client.host if http_request.client else None)
    coordinator = ResearchCoordinator(
        _store, CognitiveKernel(_store, memory_manager=_memory_manager)
    )
    try:
        campaign = coordinator.pause(campaign_id, workspace=workspace, actor="api")
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Research campaign not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return campaign.model_dump(mode="json")


@router.post("/research/campaigns/{campaign_id}/resume")
def resume_research_campaign(http_request: Request, 
    campaign_id: str,
    workspace: str,
    x_agix_xat_key: str | None = Header(default=None, alias="X-AGIX-XAT-Key"),
):
    _authorize_api_request(x_agix_xat_key, http_request.client.host if http_request.client else None)
    coordinator = ResearchCoordinator(
        _store, CognitiveKernel(_store, memory_manager=_memory_manager)
    )
    try:
        campaign = coordinator.resume(campaign_id, workspace=workspace, actor="api")
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Research campaign not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return campaign.model_dump(mode="json")


@router.get("/research/campaigns/{campaign_id}/events")
def get_research_campaign_events(http_request: Request, 
    campaign_id: str,
    workspace: str,
    x_agix_xat_key: str | None = Header(default=None, alias="X-AGIX-XAT-Key"),
):
    _authorize_api_request(x_agix_xat_key, http_request.client.host if http_request.client else None)
    if _store.get_campaign(campaign_id, workspace=workspace) is None:
        raise HTTPException(status_code=404, detail="Research campaign not found")
    return {
        "campaign_id": campaign_id,
        "events": _store.list_campaign_events(campaign_id, workspace=workspace),
    }



@router.get("/tasks")
def get_tasks():
    return {"benchmark_id": "AGI-XAT", "version": "0.2.1", "tasks": list_tasks()}


@router.post("/runs", status_code=202)
async def create_run(http_request: Request, 
    request: XATRunRequest,
    x_agix_xat_key: str | None = Header(default=None, alias="X-AGIX-XAT-Key"),
):
    if _adapter is None:
        raise HTTPException(
            status_code=503,
            detail="No AGI-XAT runtime adapter is configured; no capability test has been run.",
        )
    _authorize_api_request(x_agix_xat_key, http_request.client.host if http_request.client else None)
    try:
        job_id = await _job_manager.submit(request)
        return {
            "job_id": job_id,
            "status": "queued",
            "status_url": f"/api/xat/jobs/{job_id}",
            "result_url": f"/api/xat/jobs/{job_id}/result",
        }
    except OverflowError as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/jobs")
def list_jobs(http_request: Request, limit: int = 50, x_agix_xat_key: str | None = Header(default=None, alias="X-AGIX-XAT-Key")):
    _authorize_api_request(x_agix_xat_key, http_request.client.host if http_request.client else None)
    _store.initialize()
    return {"jobs": _job_manager.list(limit=limit)}


@router.get("/jobs/{job_id}")
def get_job(http_request: Request, job_id: str, x_agix_xat_key: str | None = Header(default=None, alias="X-AGIX-XAT-Key")):
    _authorize_api_request(x_agix_xat_key, http_request.client.host if http_request.client else None)
    job = _job_manager.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="AGI-XAT job not found")
    return job


@router.get("/jobs/{job_id}/result")
def get_job_result(http_request: Request, job_id: str, x_agix_xat_key: str | None = Header(default=None, alias="X-AGIX-XAT-Key")):
    _authorize_api_request(x_agix_xat_key, http_request.client.host if http_request.client else None)
    job = _job_manager.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="AGI-XAT job not found")
    if job["status"] != "completed" or not job.get("run_id"):
        return {"job": job, "run": None, "report": None}
    record = _store.get(job["run_id"])
    if record is None:
        raise HTTPException(status_code=500, detail="Completed AGI-XAT job has no persisted run record")
    return {
        "job": job,
        "run": record.model_dump(mode="json"),
        "report": build_report(record).model_dump(mode="json"),
    }


@router.get("/runs")
def list_runs(http_request: Request, limit: int = 50, x_agix_xat_key: str | None = Header(default=None, alias="X-AGIX-XAT-Key")):
    _authorize_api_request(x_agix_xat_key, http_request.client.host if http_request.client else None)
    _store.initialize()
    return {"runs": _store.list(limit=limit)}


@router.get("/runs/{run_id}")
def get_run(http_request: Request, run_id: str, x_agix_xat_key: str | None = Header(default=None, alias="X-AGIX-XAT-Key")):
    _authorize_api_request(x_agix_xat_key, http_request.client.host if http_request.client else None)
    record = _store.get(run_id)
    if record is None:
        raise HTTPException(status_code=404, detail="AGI-XAT run not found")
    return record.model_dump(mode="json")


@router.get("/runs/{run_id}/report")
def get_run_report(http_request: Request, run_id: str, x_agix_xat_key: str | None = Header(default=None, alias="X-AGIX-XAT-Key")):
    _authorize_api_request(x_agix_xat_key, http_request.client.host if http_request.client else None)
    record = _store.get(run_id)
    if record is None:
        raise HTTPException(status_code=404, detail="AGI-XAT run not found")
    return build_report(record).model_dump(mode="json")
