# AGI-XAT Phase 2 readiness — interim evidence report

**Phase 2 status:** NOT OPEN  
**Acceptance specification:** [Frozen Phase 2 criteria](AGI_XAT_PHASE_2_FROZEN_ACCEPTANCE_CRITERIA.md)  
**Branch:** `research/agix-xat-persistent-autonomy`  
**Frozen baseline:** `baseline/agix-xat-0.2.1-live` (unchanged)

This is an interim evidence report. It does not declare Phase 2 open or complete.

## 1. Persistent recovery and worker evidence

Task 003 CI run [#48970071042](https://github.com/m92523253-svg/AGI-x/actions/runs/48970071042) passed on commit `0cb9513a47f3c8d28e4884a11d9cfbd9079948ca`:

- 76 pytest tests passed.
- 7 unittest checks passed.
- Includes explicit activation, lease contention/expiry, fencing, pause revocation, completed sub-operation replay without a second provider call, process-kill recovery, and a process kill after a provider result is held in worker memory but before its journal commit.
- Model-transfer pairing requires matching task hashes and distinct immutable model digests.
- Strict memory-transfer acceptance requires a verified procedure and all six memory attempts per model to pass.

Latest pinned-runtime integration run [#48972188556](https://github.com/m92523253-svg/AGI-x/actions/runs/48972188556) passed on commit `7ce15afd5fbcd19e458eebfa6974826c7fe87899`. It successfully:
- installed the pinned AGI-X runtime;
- compiled AGI-XAT and the runtime adapter;
- ran AGI-XAT and real-runtime integration tests;
- ran the controlled cross-session memory experiment;
- validated the local Ollama/AGI-XAT Compose stack;
- built the independent AGI-XAT container; and
- smoke-tested the standalone service without a paid model key.

### Controlled cross-session storage artifact

Artifact ID: `16616141877`  
SHA-256: `3b2134b8e089954d0ac8fbac41ded62a603dd9af8abb0ff8e44c7da2319082a3`

The artifact confirms:
- shared-namespace retrieval after reopening SQLite and constructing an independent adapter instance; and
- default per-session isolation, where the second session correctly retrieved nothing.

**Limitations:** The provider was deterministic and planner outputs were controlled. This validates runtime/storage behavior, not live-model recall or cross-model application. SQLite is single-host storage, not distributed replication or multi-host consensus. The artifact is a 30-day GitHub Actions artifact, not yet a durable Render-hosted evidence record.

## 2. Planner and failed-attempt evidence corrections

The live paired strategy/promotion workflow [#48970120245](https://github.com/m92523253-svg/AGI-x/actions/runs/48970120245) failed closed. Its artifact contained 12 raw attempts (six baseline and six candidate); all scored 0.0, with no valid pairs and no promoted procedure.

The observed failure modes were:
- one baseline attempt received an Ollama HTTP 500;
- the remaining attempts were rejected because the planner returned plans outside the task's required node-count bounds; and
- failure-path attempt records omitted attempt-level model identity/digest, preventing the independent verifier from proving that both arms used the same immutable model.

The feature branch now contains corrective changes:
- exact node-count requirements are included in the planner prompt;
- JSON-schema generation constrains the `nodes` array with matching `minItems` and `maxItems`;
- planner rejection messages include the expected and observed node counts;
- runtime exception evidence records the planner constraints, sanitized planner diagnostics, exception type/message, and attempt-level provider/model/digest;
- budget and output-collection failures also preserve model identity; and
- planner sanitization preserves the immutable model digest.

Regression tests were added in `tests/test_xat_planner_evidence_regressions.py`. The latest pinned-runtime integration run above executed the AGI-XAT and real-runtime tests successfully. A separate generic Task 003 CI rerun against the final commit is still required; an earlier generic CI attempt failed because the new tests imported the optional pinned runtime package when it was not installed, and the tests were then changed to use an isolated Plan stub.

No benchmark evaluator or frozen task definition was relaxed.

## 3. Procedural learning promotion — security correction

An audit found that public memory methods could previously mark a procedural record verified by supplying verifier metadata. That bypass is closed in the feature branch:

- `record_procedure` always creates an unverified candidate, even if callers supply verifier-looking metadata.
- Generic `remember` normalizes procedural records to unverified.
- `verify` rejects procedural records; it remains available for semantic fact verification.
- Promotion is routed through the private capability used by the independent raw-attempt replay verifier.
- The verifier requires complete paired raw attempts, frozen task/evaluator/instance identity, evaluator replay, matching attempt-level model identity and digest, repeat stability, no paired regressions, full candidate success, and strict mean improvement.

Positive and negative tests exercise raw-run replay and attempts to forge verified status through public memory methods.

The historical affected-domain retests scored 6/6 full successes in both retests, compared with 0/6 in the original baseline. However, baseline attempts lacked complete attempt-level model identity/digest provenance. Those runs remain comparative evidence and cannot qualify for verified promotion.

## 4. Hugging Face and Render deployment findings

The existing Hugging Face Space `AGIXResearch/AGI-X-Demo` is a static HTML Space. Static Spaces serve the frontend but do not provide a running Python model worker or durable application database. It can remain the public research interface and display evidence served by a backend.

The existing Render service `agix-rsi-backend` is configured on branch `deployment/rsi-backend`, which contains the RSI/Task 002 API, not the AGI-XAT API. It must not be repointed to the research branch because that would replace the existing Task 002 deployment.

Render environment-variable names include `SUPABASE_URL`, `SUPABASE_SECRET_KEY`, and a lowercase URL alias. Render logs show the Supabase REST API returned HTTP 401 `Invalid API key` during startup on the failed deployment. The service therefore cannot currently be treated as a verified persistent store. The current AGI-XAT `XATStore` and memory store are SQLite-backed; using them on a free ephemeral Render instance would not provide durable restart-surviving evidence.

**Deployment decision:** Do not deploy AGI-XAT over the existing RSI service or claim persistent Render storage until a separate AGI-XAT service and a durable storage target are configured and verified. The existing HF static Space should be treated as a frontend, not the experiment execution host.

## 5. Phase 2 entry decision

**Not ready to open Phase 2.**

Remaining blockers:
1. Re-run generic Task 003 CI against the final feature-branch commit and confirm green status.
2. Run a live paired strategy experiment with the corrected planner and failure evidence; inspect all raw attempts and require attempt-level immutable model identity/digest.
3. Pass independent replay/promotion and persist a genuinely verified procedure.
4. Run fresh-session transfer with the promoted procedure; the memory-transfer task must be present and pass for both model versions.
5. Establish a dedicated AGI-XAT Render deployment and durable storage path without replacing the existing Task 002 service. Resolve the invalid Supabase credential or choose another explicitly durable store.
6. Connect the Hugging Face static frontend to the dedicated AGI-XAT backend and verify the full frontend → API → job → evidence retrieval path.
7. Publish a final readiness decision with raw artifact links and checksums.

Until all entry-gate conditions in the frozen acceptance specification pass, Phase 2 remains pre-registered but unopened.
