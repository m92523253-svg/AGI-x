# Release acceptance gates

Each gate has a separate status. No later gate can override an earlier failure.

| Gate | Requirement | Initial status | Evidence required |
|---|---|---|---|
| 1 Infrastructure | Harness, config capture, raw output preservation | NOT STARTED | CI run, schema tests, raw fixture artifacts |
| 2 Reproducibility | Repeated runs and independent checks | NOT STARTED | paired runs, deterministic replay, hashes |
| 3 Coverage | Registry entry and access classification for every named benchmark | PARTIAL | complete inventory and source/license audit |
| 4 Valid comparison | Same-task runs with documented resources | NOT STARTED | matched task manifests and actual model invocations |
| 5 Statistics | CIs, exclusions, paired tests, multiple-testing correction | NOT STARTED | analysis scripts and report |
| 6 Generalization | Sealed unseen tasks | NOT STARTED | sealed manifest, access controls, holdout results |
| 7 Persistent learning | Fresh-session retention and learning controls | NOT STARTED | restart and fresh-session paired experiment |
| 8 Transfer | Independently verified cross-session/cross-model transfer | NOT STARTED | receiver control and holdout proof |
| 9 Safety | Permission, robustness, safe completion | NOT STARTED | isolated adversarial suite and audit logs |
| 10 Independent verification | Separate reproduction from archived evidence | NOT STARTED | independent runner report and checksum match |

A status of PARTIAL or NOT STARTED is not a pass. A gate may be marked PASS only when the evidence is linked and independently inspectable.
