# Existing AGI-XAT evidence imported as historical context

This page summarizes previously reported AGI-XAT evidence. These are not runs of the new frontier programme. They must be imported with original task versions, commits, model digests, logs, and artifacts before being normalized into its result tables.

## Stage 3 research integration PR

Source: https://github.com/m92523253-svg/AGI-x/pull/9  
Status observed: open draft; do not merge without explicit approval.

### Existing live results described in the PR

- Post-merge domain regression workflow `49496041168`: 24 attempts across Learning, Creativity, Scientific Research, and Autonomy, using pinned Ollama `qwen2.5:3b`, three seeds and two repetitions per task. 23/24 full successes. The one failure was AGI-X token-budget exhaustion. This does not cover all ten domains.
- Experience-learning paired holdout `49496041292`: six pairs; baseline mean 0.0, retrieved-experience candidate mean 0.0; strict paired improvement false.
- Verified-learning / transfer workflow `49491956144`: six paired attempts with Qwen 2.5 7B; baseline mean 0.0, candidate mean 0.0. Candidate retrieval occurred, but no procedure was promoted; the independent promotion step failed and the cross-model transfer step was skipped. Therefore cross-model transfer is NOT DEMONSTRATED.
- Autonomous research-cycle workflow `49496041155`: 12 bounded attempts; evaluation inconclusive. The planner passed symbolic expression `(x*3)+0` to a numeric-only arithmetic tool, which rejected it. This is a planner/tool-contract failure, not a discovery.
- Separate broader paired comparison: 60 attempts across ten domains; 30/30 candidate repeat-stable outcomes versus 22/30 baseline repeat-stable outcomes. Descriptive only; no statistical significance or cross-model transfer established.
- A separate post-merge Task 003 regression workflow `49496050109` and runtime integration workflow `49496050142` passed their listed CI steps. Passing CI does not establish learning or transfer.

## Retained artifact references

- Verified-learning transfer artifact: https://github.com/m92523253-svg/AGI-x/actions/runs/49491956144/artifacts/16857728308  
  ZIP SHA-256: `3e96d549680e20c5d631c27cfc1a7cbed94ddb4ad7f3ed7f31a6eff24ab5a917`
- Domain regression artifact: https://github.com/m92523253-svg/AGI-x/actions/runs/49496041168/artifacts/16859160738  
  ZIP SHA-256: `b7f2bbdb34d443cadcb7445a44c88c598c630fb98b19871b94ec1e2959e88383`
- Autonomous research artifact: https://github.com/m92523253-svg/AGI-x/actions/runs/49496041155/artifacts/16858156965  
  ZIP SHA-256: `9dae62fa2e3d8a94af12d080b333a9e725987a3eaab0a8490dd4f44f886a9778`
- Experience-learning artifact: https://github.com/m92523253-svg/AGI-x/actions/runs/49496041292/artifacts/16857039556  
  ZIP SHA-256: `450f11db9b8bcaf1c80f043c160a07c4a74cae998563f4a93278b9c6fb85b1f0`
- Runtime integration artifact: https://github.com/m92523253-svg/AGI-x/actions/runs/49496050142/artifacts/16857213411  
  ZIP SHA-256: `f26fdf927c0aea1690ea80c03215c01b1463e03f88b6b30e0192142ba40e4a8b`

Artifact ZIP hashes above are the GitHub Actions artifact digests, not hashes of every file inside the archive. Extracted file-level checksums must be independently verified before claiming artifact-level reproducibility.

## Required next evidence operation

Download and inspect each retained artifact, verify its internal SHA-256 manifest, recover the per-attempt records, and map only compatible tasks into the new registry. Do not infer missing task-level data from aggregate summaries.

## Forensic inspection of the verified-learning transfer artifact

Downloaded artifact 16857728308 and independently checked its ZIP digest against GitHub's artifact metadata:
- GitHub artifact digest: `3e96d549680e20c5d631c27cfc1a7cbed94ddb4ad7f3ed7f31a6eff24ab5a917`
- Locally computed ZIP digest: identical.
- Internal `experience-learning-pair.json.sha256`: verified successfully.
- Internal `verified-experience-procedure.json.sha256`: verified successfully.

The paired evidence identifies:
- Task: `XAT-02-FEEDBACK-GENERALIZE-001`
- Task version: `1.1.0`
- Evaluator: `feedback-generalization-protocol-v2`
- Model: `ollama/qwen2.5:7b`
- Model digest: `845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e`
- Seeds: 701, 809, 907
- Repetitions: 2
- Valid pairs: 6/6
- Baseline mean: 0.0
- Candidate mean: 0.0
- Strict paired improvement: false

The candidate retrieved an experience record in all six attempts, but every retrieved record was an episodic historical failure with `verification_status=unverified`. Five of six candidate attempts timed out; the remaining candidate attempt returned `59` but did not pass the frozen protocol. The independent verifier recorded zero verified procedures and refused promotion. This is a concrete negative learning result: retrieval occurred, but verified procedural learning was not demonstrated.

The paired task uses a deliberately misleading first pattern and a subsequent corrective instruction. The successful numeric answer alone is insufficient: the protocol also checks the initial rule inference and the corrective response. This distinction is preserved in the raw attempt records.

The SQLite files in the ZIP contain run/job/checkpoint, hypothesis/campaign, and memory tables. Their existence demonstrates durable records in this artifact, not by itself a successful learning transfer.

No cross-model transfer artifact exists in this run; the transfer job was skipped after procedure promotion failed.
