# AGI-XAT long-duration autonomous research — Stage 6

**Work branch:** `research/agix-xat-persistent-autonomy`  
**Status:** Resumable campaign coordinator and authenticated campaign API implemented; background scheduling and live multi-provider campaigns remain open.

## Research campaign model

A campaign contains an objective and an ordered dependency graph of milestones. Each milestone defines:
- frozen task IDs and seeds;
- repeat count;
- prerequisite milestones;
- associated hypothesis IDs;
- minimum mean score and success-rate acceptance criteria;
- repeat-stability requirement;
- per-attempt wall-time, model-call, tool-call and token budgets.

The coordinator executes one task/seed/repetition attempt per advance operation. It persists the milestone's current attempt key and stable run ID before execution. The runner then writes per-attempt checkpoints. If the process stops during a milestone, a later advance reuses the same run ID and resumes completed attempts instead of discarding progress.

If a run record was saved but the campaign state update was interrupted, the coordinator reads the existing run and reconstructs a missing metacognitive report without invoking the model again.

## Acceptance and evidence

Milestones are completed only when their measured attempts satisfy the configured mean-score and success-rate thresholds and, when required, repeated attempts are stable. Dependencies are enforced; a dependent milestone cannot start until its prerequisites complete. Failed criteria block the milestone and campaign rather than silently advancing.

Each campaign stores:
- milestone states and current checkpoint;
- run IDs and evidence references;
- cumulative attempt, wall-time, model-call and tool-call usage;
- model identities used across the campaign;
- revision-controlled state and append-only campaign events.

When explicitly enabled, a completed milestone can update its associated non-terminal hypotheses using the run evidence. Supported hypotheses require evidence references; failed milestone criteria become inconclusive rather than automatically being declared false.

## Resource ceilings

Each attempt is capped at 180 seconds, four model calls, eight tool calls and 4096 tokens. A milestone is capped at 50 planned attempts. Campaigns support up to ten milestones, 200 total attempts, 24 hours of planned wall time, 500 model calls and 1000 tool calls. Defaults are lower: 20 attempts, one hour, 80 model calls and 160 tool calls. Creation validates the full planned resource budget before storing the campaign.

The architecture is extensible across more domains and milestone types, but execution is deliberately not unbounded. Resource ceilings, evidence requirements and permission boundaries remain mandatory.

## API

All routes require the AGI-XAT API key:
- `POST /api/xat/research/campaigns` — create and validate a campaign.
- `GET /api/xat/research/campaigns?workspace=...` — list campaigns.
- `GET /api/xat/research/campaigns/{id}?workspace=...` — inspect state.
- `POST /api/xat/research/campaigns/{id}/advance?workspace=...` — execute or resume one bounded attempt.
- `POST /api/xat/research/campaigns/{id}/pause?workspace=...` — pause.
- `POST /api/xat/research/campaigns/{id}/resume?workspace=...` — resume a paused campaign.
- `GET /api/xat/research/campaigns/{id}/events?workspace=...` — inspect the audit trail.

The API's `advance` operation intentionally executes one attempt, not an unbounded loop. An external scheduler or operator can call it repeatedly until the campaign completes. The coordinator also provides a bounded in-process multi-advance method for controlled orchestration.

## Verification evidence

- Campaign dependency ordering, repeated milestone acceptance, hypothesis update, process-restart checkpoint recovery and model replacement: [Task 003 run #48954701649](https://github.com/m92523253-svg/AGI-x/actions/runs/48954701649) — successful.\n- Pinned AGI-X runtime integration, Compose validation, container build and standalone health check: [run #48954701667](https://github.com/m92523253-svg/AGI-x/actions/runs/48954701667) — successful.
- The model-replacement test restores a checkpoint created under provider A/model A, then executes the unfinished task under provider B/model B. Both identities remain in the campaign evidence.
- The campaign API lifecycle tests cover creation, listing, pause/resume, revision history, authentication and the no-model guard.

## Remaining Stage 6 work

- Add a durable campaign scheduling queue and worker so campaigns can progress without a user repeatedly calling `advance`; the current API is resumable but not an always-on background agent.
- Add process-kill fault injection during an actual model call, not only a persisted interrupted-state simulation.
- Run a live multi-provider campaign and publish its complete artifacts.
- Add backup/restore and replication tests. Current SQLite continuity is single-host and depends on the underlying database volume surviving.
- Add explicit approval gates for campaigns that request broader tools, external network access or actions beyond read-only research.
