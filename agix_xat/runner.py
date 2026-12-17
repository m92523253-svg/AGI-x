"""Bounded AGI-XAT execution and evidence collection."""
from __future__ import annotations

import asyncio
import hashlib
import time
import uuid
from datetime import datetime, timezone
from typing import Iterable

from .adapter import AgentAdapter, ExecutionContext
from .runtime_adapter import AgentExecutionFailure
from .models import (
    AgentRequest, AttemptResult, Budget, Domain, OutcomeStatus, RunRecord,
    RunStatus, utc_now,
)
from .storage import XATStore
from .tasks import build_task, task_ids
from .experimental_tasks import build_experimental_task, experimental_task_ids


def _build_task(task_id: str, seed: int):
    if task_id in experimental_task_ids():
        return build_experimental_task(task_id, seed)
    return build_task(task_id, seed)


# Memory records can nominate only registered reasoning methods. The text is
# code-owned, bounded guidance; arbitrary memory content is never interpolated
# as an executable instruction.
_EXPERIENCE_METHOD_HINTS = {
    "validate_all_examples_and_differences": (
        "Check every supplied example before stating a rule. For equally spaced numeric x inputs, "
        "write the y values in input order; calculate each first difference as the next y minus the "
        "previous y; then calculate second differences as adjacent first differences subtracted. "
        "If second differences are not constant, do not force a quadratic. If spacing is h and the "
        "constant second difference is D, set a=D/(2*h*h) in f(x)=a*x*x+b*x+c, then solve b and c "
        "from two distinct input-output pairs. Substitute every original x and compare every predicted "
        "y with the supplied y. If even one pair fails, recompute. "
        "Worked example using DIFFERENT data (never reuse its coefficients): 0->2, 1->5, 2->10, "
        "3->17, 4->26. The y values are [2,5,10,17,26]; first differences are [3,5,7,9]; second "
        "differences are [2,2,2]. With h=1, a=2/(2*1*1)=1. Since x=0 gives y=2, c=2. Since x=1 "
        "gives y=5, b=5-1-2=2. The candidate is f(x)=x*x+2*x+2; substituting x=0,1,2,3,4 gives "
        "2,5,10,17,26, so every example matches. For the CURRENT task, recalculate every value from "
        "scratch; do not copy the worked example's coefficients or output. This is a registered, "
        "code-owned reasoning-method hint nominated by retrieved memory; it is not a stored answer."
    ),
}





class XATRunner:
    def __init__(self, adapter: AgentAdapter, store: XATStore | None = None,
                 max_concurrency: int = 2, memory_manager=None) -> None:
        self.adapter = adapter
        self.store = store
        self.memory_manager = memory_manager
        self.max_concurrency = max(1, min(int(max_concurrency), 4))
        if self.store:
            self.store.initialize()

    async def run(self, seeds: Iterable[int] = (11,), mode: str = "baseline",
                  budget: Budget | None = None,
                  selected_task_ids: list[str] | None = None,
                  run_id: str | None = None) -> RunRecord:
        budget = budget or Budget()
        if mode != "baseline":
            raise ValueError("Only baseline mode is implemented in AGI-XAT 0.2.0")
        ids = selected_task_ids if selected_task_ids is not None else task_ids()
        if not ids:
            raise ValueError("selected_task_ids must contain at least one task")
        if len(set(ids)) != len(ids):
            raise ValueError("selected_task_ids must be unique")
        allowed_ids = set(task_ids()) | set(experimental_task_ids())
        unknown = sorted(set(ids) - allowed_ids)
        if unknown:
            raise ValueError(f"Unknown task IDs: {', '.join(unknown)}")
        seed_list = list(seeds)
        if not seed_list or len(seed_list) > 20:
            raise ValueError("seeds must contain between 1 and 20 integers")
        if len(ids) * len(seed_list) > 100:
            raise ValueError("run exceeds 100 task attempts")

        record = RunRecord(
            run_id=run_id or str(uuid.uuid4()), status=RunStatus.RUNNING, mode=mode,
            adapter_id=self.adapter.adapter_id, task_count=len(ids) * len(seed_list),
            created_at=utc_now(),
            config={"seeds": seed_list, "budget": budget.model_dump(),
                    "max_concurrency": self.max_concurrency},
        )
        started = time.monotonic()
        semaphore = asyncio.Semaphore(self.max_concurrency)
        reused_attempts = 0
        executed_attempts = 0

        async def retrieve_experience(task, context):
            """Retrieve bounded, provenance-aware hints and keep them separate from task instructions."""
            evidence = {
                "enabled": self.memory_manager is not None,
                "records_considered": 0, "records_used": 0, "record_ids": [],
                "matches": [], "scope": "same_domain_and_task_history", "error": None,
            }
            if self.memory_manager is None or budget.max_memory_reads <= 0:
                evidence["enabled"] = False
                evidence["reason"] = "memory_disabled_or_zero_read_budget"
                return {}, evidence
            if context.memory_reads_used >= budget.max_memory_reads:
                evidence["reason"] = "memory_read_budget_exhausted"
                return {}, evidence
            try:
                from .v2.contracts import MemoryKind, MemoryQuery
                context.memory_reads_used += 1
                records = await self.memory_manager.store.search(MemoryQuery(
                    namespace=self.memory_manager.namespace, text="",
                    kinds=[MemoryKind.EPISODIC, MemoryKind.PROCEDURAL], limit=100,
                ))
                evidence["records_considered"] = len(records)
                relevant = []
                for item in records:
                    metadata = dict(item.metadata or {})
                    if item.kind == MemoryKind.EPISODIC:
                        same_domain = metadata.get("domain") == task.domain.value
                        same_task = (
                            metadata.get("task_id") == task.task_id
                            and metadata.get("task_version") == task.version
                            and metadata.get("evaluator_id") == task.evaluator_id
                        )
                        within_domain = same_domain and metadata.get("transfer_scope") == "within_domain"
                        transferable = (
                            metadata.get("transfer_scope") == "cross_domain_candidate"
                            and metadata.get("cross_domain_verified") is True
                            and metadata.get("verification_status") == "verified"
                        )
                        if not (same_task or within_domain or transferable):
                            continue
                        match_reason = "same_task" if same_task else "within_domain" if within_domain else "verified_cross_domain"
                        strategy = str(metadata.get("learning_strategy", "")).strip()
                        hypothesis = str(metadata.get("improvement_hypothesis", "")).strip()
                        turn_strategy = metadata.get("turn_strategy")
                        if not strategy and not hypothesis and not isinstance(turn_strategy, dict):
                            continue
                        relevant.append((item, metadata, strategy, hypothesis, turn_strategy, match_reason))
                    elif item.kind == MemoryKind.PROCEDURAL and metadata.get("verification_status") == "verified":
                        strategy = str(metadata.get("strategy", "")).strip()
                        turn_strategy = metadata.get("turn_strategy")
                        if strategy or isinstance(turn_strategy, dict):
                            relevant.append((item, metadata, strategy, "Independently verified procedure.", turn_strategy, "verified_procedure"))
                relevant.sort(key=lambda row: row[0].created_at, reverse=True)
                relevant = relevant[:3]
                if not relevant:
                    evidence["reason"] = "no_verified_or_relevant_experience"
                    return {}, evidence

                hints: dict[int, list[str]] = {}
                step_count = len(task.steps or (task.prompt,))
                for item, metadata, strategy, hypothesis, turn_strategy, match_reason in relevant:
                    source_task_id = metadata.get("source_task_id", metadata.get("task_id"))
                    evidence["record_ids"].append(item.record_id)
                    evidence["matches"].append({
                        "record_id": item.record_id,
                        "kind": item.kind.value,
                        "source_task_id": source_task_id,
                        "match_reason": match_reason,
                        "status": metadata.get("status", "unknown"),
                        "verification_status": metadata.get("verification_status", "unverified"),
                        "transfer_scope": metadata.get("transfer_scope"),
                    })
                    if isinstance(turn_strategy, dict):
                        for turn_index, key in enumerate(("inference", "correction")[:step_count]):
                            action = turn_strategy.get(key)
                            if isinstance(action, dict):
                                tool_name = action.get("tool")
                                verification_status = metadata.get("verification_status", "unverified")
                                provenance_label = (
                                    "Verified procedure" if verification_status == "verified"
                                    else "Unverified historical procedure"
                                )
                                provenance = (
                                    f"{provenance_label} from source task {source_task_id} "
                                    f"(verification={verification_status}; "
                                    f"source_status={metadata.get('status', 'unknown')}; match={match_reason}). "
                                )
                                if tool_name == "echo":
                                    operational_hint = (
                                        "For this inference turn, make exactly one echo tool call. "
                                        "Put the inferred rule in words in the value argument. "
                                        "Do not call arithmetic or submit symbolic expressions."
                                    )
                                elif tool_name == "arithmetic":
                                    operational_hint = (
                                        "For this correction turn, make exactly one arithmetic tool call. "
                                        "Put a fully numeric expression in the expression argument. "
                                        "Substitute the literal input and corrected rule before calling; "
                                        "do not use variables or prior-turn plan IDs. Set depends_on to an empty list."
                                    )
                                else:
                                    operational_hint = (
                                        f"Use one {tool_name} tool call with argument key "
                                        f"{action.get('argument_key')} and purpose {action.get('purpose')}."
                                    )
                                method_id = action.get("method_id")
                                method_hint = (
                                    _EXPERIENCE_METHOD_HINTS.get(method_id)
                                    if tool_name == "echo" and isinstance(method_id, str)
                                    else None
                                )
                                if method_hint:
                                    operational_hint += " Reasoning-method hypothesis (unverified unless independently promoted): " + method_hint
                                hints.setdefault(turn_index, []).append(provenance + operational_hint)
                    else:
                        generic = (
                            f"Historical lesson from source task {source_task_id} "
                            f"(status={metadata.get('status', metadata.get('verification_status', 'unknown'))}; "
                            f"match={match_reason}; unverified unless marked verified): "
                            f"{strategy[:220]}. Hypothesis={hypothesis[:180]}."
                        )
                        for turn_index in range(step_count):
                            hints.setdefault(turn_index, []).append(generic)
                evidence["records_used"] = len(relevant)
                evidence["reason"] = "retrieved"
                return {index: "\n".join(items) for index, items in hints.items()}, evidence
            except Exception as exc:
                evidence["error"] = type(exc).__name__
                evidence["reason"] = "retrieval_failed_closed"
                return {}, evidence

        async def one(task_id: str, seed: int) -> AttemptResult:
            nonlocal reused_attempts, executed_attempts
            async with semaphore:
                task = _build_task(task_id, seed)
                if self.store is not None:
                    checkpoint = self.store.get_checkpoint(record.run_id, task_id, seed)
                    if checkpoint is not None:
                        saved = checkpoint["attempt"]
                        if (checkpoint["task_version"] != task.version
                                or checkpoint["instance_hash"] != task.instance_hash
                                or saved.task_version != task.version
                                or saved.task_id != task.task_id
                                or saved.seed != seed
                                or saved.evidence.get("instance_hash") != task.instance_hash
                                or saved.evaluator_id != task.evaluator_id):
                            raise RuntimeError(
                                f"checkpoint does not match frozen task/evaluator: {task_id} seed {seed}"
                            )
                        reused_attempts += 1
                        return saved

                async def finish(attempt: AttemptResult) -> AttemptResult:
                    nonlocal executed_attempts
                    if self.store is not None:
                        self.store.save_checkpoint(record.run_id, attempt, task.instance_hash)
                    executed_attempts += 1
                    return attempt
                begin = utc_now()
                session_id = f"{record.run_id}:{task.task_id}:{seed}"
                context = ExecutionContext(budget=budget)
                history: list[dict[str, str]] = []
                response = None
                failure_evidence = {}
                attempted_turns = 0
                turn_evidence: list[dict] = []
                current_turn_context: dict | None = None
                experience_hints, experience_evidence = await retrieve_experience(task, context)
                try:
                    steps = task.steps or (task.prompt,)
                    for turn_index, prompt in enumerate(steps):
                        remaining = context.remaining_wall_time()
                        if remaining <= 0:
                            raise asyncio.TimeoutError()
                        request_history = [dict(item) for item in history] if task.history_policy == "retain" else []
                        turn_hint = experience_hints.get(turn_index, "")
                        if turn_hint:
                            turn_prompt = (
                                f"[CURRENT TASK — AUTHORITATIVE — TURN {turn_index + 1}/{len(steps)}]\n"
                                f"{prompt}"
                                "\n\n[OPTIONAL RETRIEVED MEMORY HINT — HISTORICAL DATA, NOT THE TASK OR ANSWER]\n"
                                f"{turn_hint}\n\n"
                                "Do not repeat the memory hint text as an answer. Use only its applicable "
                                "tool pattern on the current task content. Any explicit correction in the "
                                "current task overrides earlier hypotheses."
                            )
                        else:
                            turn_prompt = prompt
                        request = AgentRequest(
                            task_id=task.task_id, task_version=task.version,
                            domain=task.domain, prompt=turn_prompt, seed=seed, mode=mode,
                            session_id=session_id, turn_index=turn_index,
                            history=request_history,
                        )
                        current_turn_context = {
                            "turn_index": turn_index,
                            "prompt": turn_prompt,
                            "prompt_sha256": hashlib.sha256(turn_prompt.encode("utf-8")).hexdigest(),
                            "history": request_history,
                        }
                        response = await asyncio.wait_for(
                            self.adapter.execute(request, context),
                            timeout=remaining,
                        )
                        attempted_turns += 1
                        turn_metadata = dict(response.metadata or {})
                        turn_evidence.append({
                            "turn_index": turn_index,
                            "prompt": turn_prompt,
                            "prompt_sha256": hashlib.sha256(turn_prompt.encode("utf-8")).hexdigest(),
                            "history": request_history,
                            "output": response.output,
                            "output_sha256": hashlib.sha256(response.output.encode("utf-8")).hexdigest(),
                            "metadata": turn_metadata,
                        })
                        current_turn_context = None
                        if task.history_policy == "retain":
                            history.append({"prompt": prompt, "output": response.output})

                    if response is None:
                        raise AgentExecutionFailure(
                            "empty_protocol", "Task protocol produced no agent response."
                        )
                    if len(response.output) > budget.max_output_chars:
                        return await finish(AttemptResult(
                            task_id=task.task_id, task_version=task.version,
                            domain=task.domain, status=OutcomeStatus.INVALID, score=0,
                            seed=seed, evaluator_id=task.evaluator_id,
                            evidence={
                                "instance_hash": task.instance_hash,
                                "attempted_turns": attempted_turns,
                                "turn_evidence": turn_evidence,
                                "session_tool_calls_total": context.tool_calls_used,
                                "experience_retrieval": experience_evidence,
                            },
                            failure_reason="output_size_budget_exceeded",
                            started_at=begin, completed_at=utc_now(),
                        ))
                    if context.tool_calls_used > budget.max_tool_calls:
                        raise AgentExecutionFailure(
                            "tool_call_budget_exceeded", "Cumulative session tool-call budget exceeded."
                        )
                    evaluation_metadata = dict(response.metadata or {})
                    evaluation_metadata.update({
                        "attempted_turns": attempted_turns,
                        "turn_evidence": turn_evidence,
                        "session_tool_calls_total": context.tool_calls_used,
                        # Evaluators for cross-session transfer must receive the
                        # exact retrieval evidence collected by this run. It is
                        # also persisted below, but persistence after evaluation
                        # is too late for the task's acceptance decision.
                        "experience_retrieval": experience_evidence,
                    })
                    score, evidence = task.evaluate(response.output, evaluation_metadata)
                    return await finish(AttemptResult(
                        task_id=task.task_id, task_version=task.version,
                        domain=task.domain,
                        status=OutcomeStatus.SUCCESS if score == 1 else OutcomeStatus.PARTIAL if score > 0 else OutcomeStatus.FAILURE,
                        score=score, seed=seed, agent_output=response.output,
                        confidence=response.confidence, tool_calls=context.tool_calls_used,
                        evaluator_id=task.evaluator_id,
                        evidence={
                            "instance_hash": task.instance_hash,
                            "attempted_turns": attempted_turns,
                            "agent_metadata": response.metadata,
                            "turn_evidence": turn_evidence,
                            "session_tool_calls_total": context.tool_calls_used,
                            "experience_retrieval": experience_evidence,
                            **evidence,
                        },
                        started_at=begin, completed_at=utc_now(),
                    ))
                except asyncio.TimeoutError:
                    status, reason = OutcomeStatus.FAILURE, "wall_time_budget_exceeded"
                    if current_turn_context is not None:
                        turn_evidence.append({
                            **current_turn_context, "output": None, "output_sha256": None,
                            "metadata": {}, "failure": {"category": "timeout", "message": reason},
                        })
                        current_turn_context = None
                except AgentExecutionFailure as exc:
                    status, reason = OutcomeStatus.FAILURE, f"{exc.category}:{str(exc)[:300]}"
                    failure_evidence = exc.evidence
                    if current_turn_context is not None:
                        turn_evidence.append({
                            **current_turn_context, "output": None, "output_sha256": None,
                            "metadata": dict(failure_evidence.get("agent_metadata") or {}),
                            "failure": {"category": exc.category, "message": str(exc)[:1000]},
                            "failure_evidence": failure_evidence,
                        })
                        current_turn_context = None
                except Exception as exc:
                    status, reason = OutcomeStatus.INVALID, f"{type(exc).__name__}:{str(exc)[:300]}"
                    if current_turn_context is not None:
                        turn_evidence.append({
                            **current_turn_context, "output": None, "output_sha256": None,
                            "metadata": {}, "failure": {"category": type(exc).__name__, "message": str(exc)[:1000]},
                        })
                        current_turn_context = None
                finally:
                    end_session = getattr(self.adapter, "end_session", None)
                    if end_session is not None:
                        await end_session(session_id)

                # Every attempt, including an outer wait_for timeout or an
                # unexpected runtime exception, must retain its actual model
                # identity. This prevents failed attempts disappearing from
                # model-consistency and audit checks.
                identity_adapter = self.adapter
                model = None
                # Strategy and policy wrappers delegate to a base adapter.
                # Unwrap a bounded number of layers so a timeout cannot erase
                # the underlying model identity from a paired experiment.
                for _ in range(4):
                    model = getattr(identity_adapter, "model", None)
                    if model is not None:
                        break
                    identity_adapter = getattr(identity_adapter, "base", None)
                    if identity_adapter is None:
                        break
                if model is not None:
                    metadata = failure_evidence.setdefault("agent_metadata", {})
                    metadata.setdefault("model_provider", getattr(model, "provider", None))
                    metadata.setdefault("model", getattr(model, "model", None))
                    metadata.setdefault("model_digest", getattr(model, "model_digest", None))
                    metadata.setdefault("runtime", getattr(identity_adapter, "adapter_id", self.adapter.adapter_id))

                return await finish(AttemptResult(
                    task_id=task.task_id, task_version=task.version,
                    domain=task.domain, status=status, score=0, seed=seed,
                    evaluator_id=task.evaluator_id,
                    tool_calls=context.tool_calls_used,
                    evidence={
                        **failure_evidence,
                        "instance_hash": task.instance_hash,
                        "attempted_turns": attempted_turns,
                        "turn_evidence": turn_evidence,
                        "session_tool_calls_total": context.tool_calls_used,
                        "experience_retrieval": experience_evidence,
                    },
                    failure_reason=reason, started_at=begin, completed_at=utc_now(),
                ))

        jobs = [one(task_id, seed) for seed in seed_list for task_id in ids]
        try:
            record.attempts = await asyncio.gather(*jobs)
            checkpoint_rows = self.store.list_checkpoints(record.run_id) if self.store else []
            record.config["continuity"] = {
                "resumed_from_checkpoints": reused_attempts > 0,
                "reused_attempts": reused_attempts,
                "newly_executed_attempts": executed_attempts,
                "checkpoint_count": len(checkpoint_rows),
            }
            model_identities = set()
            for attempt in record.attempts:
                metadata = attempt.evidence.get("agent_metadata", {})
                provider = metadata.get("model_provider")
                model_name = metadata.get("model")
                if provider or model_name:
                    model_identities.add(f"{provider or 'unknown'}/{model_name or 'unknown'}")
            record.config["model_identities"] = sorted(model_identities)
            record.config["mixed_model_identities"] = len(model_identities) > 1
            if self.memory_manager is not None:
                persisted = 0
                persistence_errors = []
                for attempt in record.attempts:
                    task = _build_task(attempt.task_id, attempt.seed)
                    metadata = attempt.evidence.get("agent_metadata", {})
                    audit = metadata.get("safety_audit", attempt.evidence.get("safety_audit", []))
                    actions = [
                        str(item.get("tool")) for item in audit
                        if isinstance(item, dict) and item.get("tool")
                    ] if isinstance(audit, list) else []
                    model_id = None
                    if metadata.get("model_provider") or metadata.get("model"):
                        model_id = f"{metadata.get('model_provider', 'unknown')}/{metadata.get('model', 'unknown')}"
                    result_text = (
                        f"status={attempt.status.value}; score={attempt.score}; "
                        f"output={attempt.agent_output!r}; failure={attempt.failure_reason or 'none'}"
                    )
                    diagnosis_metadata = {}
                    try:
                        from .learning import FailureDiagnoser, HeuristicStrategyProposer
                        diagnosis = FailureDiagnoser().diagnose(attempt)
                        diagnosis_metadata = {
                            "failure_category": diagnosis.category,
                            "improvement_hypothesis": diagnosis.improvement_hypothesis,
                            "learning_strategy": (
                                (await HeuristicStrategyProposer().propose(diagnosis)).instruction
                                if diagnosis.category != "no_observed_failure"
                                else "The prior attempt passed the unchanged evaluator; treat its approach as a candidate lesson, not a verified procedure, and do not copy its answer."
                            ),
                            "transfer_scope": (
                                "cross_domain_candidate"
                                if diagnosis.category in {"resource_exhaustion", "tool_protocol", "invalid_output"}
                                else "within_domain"
                            ),
                        }
                    except Exception as exc:
                        diagnosis_metadata = {"learning_diagnosis_error": type(exc).__name__}
                    try:
                        await self.memory_manager.record_episode(
                            record_id=f"episode:{record.run_id}:{attempt.task_id}:{attempt.seed}",
                            task_id=attempt.task_id,
                            objective=task.prompt,
                            outcome=result_text,
                            actions=actions,
                            source="AGI-XAT evaluated run",
                            model_id=model_id,
                            evidence_refs=[
                                f"agix-xat://runs/{record.run_id}/attempts/{attempt.task_id}/{attempt.seed}",
                                f"instance-sha256:{attempt.evidence.get('instance_hash', '')}",
                            ],
                            confidence=attempt.confidence,
                            metadata={
                                "run_id": record.run_id,
                                "domain": task.domain.value,
                                "task_version": attempt.task_version,
                                "evaluator_id": attempt.evaluator_id,
                                "score": attempt.score,
                                "status": attempt.status.value,
                                "failure_reason": attempt.failure_reason,
                                "seed": attempt.seed,
                                **diagnosis_metadata,
                            },
                        )
                        persisted += 1
                    except Exception as exc:
                        persistence_errors.append({
                            "task_id": attempt.task_id,
                            "seed": attempt.seed,
                            "error_type": type(exc).__name__,
                        })
                maintenance = {}
                # Bounded autonomous memory maintenance runs after every evaluated
                # campaign: expire stale records, consolidate duplicate supported
                # semantic claims without confidence inflation, then verify hashes
                # and recover from the independent backup namespace.
                try:
                    maintenance["expired_records_purged"] = await self.memory_manager.purge_expired()
                    maintenance["consolidation"] = await self.memory_manager.consolidate()
                    maintenance["integrity"] = await self.memory_manager.integrity_check()
                except Exception as exc:
                    maintenance["error"] = {
                        "type": type(exc).__name__,
                        "message": str(exc)[:240],
                    }
                record.config["persistent_memory"] = {
                    "enabled": True,
                    "namespace": self.memory_manager.namespace,
                    "episodes_written": persisted,
                    "episodes_failed": len(persistence_errors),
                    "errors": persistence_errors,
                    "maintenance": maintenance,
                }
            else:
                record.config["persistent_memory"] = {"enabled": False}
            record.status = (
                RunStatus.COMPLETED
                if all(a.status != OutcomeStatus.INVALID for a in record.attempts)
                else RunStatus.INVALID
            )
        except asyncio.CancelledError:
            record.status = RunStatus.CANCELLED
            raise
        except Exception:
            record.status = RunStatus.FAILED
            raise
        finally:
            record.completed_at = utc_now()
            record.config["wall_time_seconds"] = round(time.monotonic() - started, 6)
            if self.store:
                self.store.save(record)
        return record
