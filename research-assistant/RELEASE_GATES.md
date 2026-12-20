# Release gates (truthful status)

| Gate | Status | Evidence required |
|---|---|---|
| Independent of Base44 | PASS (source architecture only) | No Base44 SDK, URL or authentication dependency |
| FastAPI + SQLite backend | IMPLEMENTED, tests not rerun | Green pytest CI |
| Ollama adapter | IMPLEMENTED, live model test BLOCKED | Successful real Ollama request |
| OpenAI-compatible adapter | IMPLEMENTED, live provider test BLOCKED | Successful real provider request |
| Seven model-backed modes | IMPLEMENTED in backend routing, live validation BLOCKED | Seven provider-backed integration cases |
| Conversation persistence | IMPLEMENTED, restart test pending | Green persistence test and restart acceptance |
| Memory CRUD and retrieval | Backend CRUD + Android create/edit/delete UI implemented; validation pending | Green API tests and Android interaction test |
| Evidence provenance | Excerpt SHA-256 and Android capture/review implemented; source URL fetching not implemented | Hash validation and source-fetch implementation |
| Research records | Backend CRUD and Android create/list workflow implemented; update/delete UI incomplete | CRUD and Android acceptance tests |
| GitHub inspection | Metadata, commit and Actions run read-only endpoints implemented; tests pending | GitHub API integration tests |
| Experiment design | Implemented in backend and Android UI | API and UI tests |
| Experiment execution | Bounded numeric expression evaluator implemented; not a general code sandbox; results explicitly unverified | Safety tests, resource-limit tests and independent reproducibility verification |
| PROMETHEUS CSG lifecycle | Interfaces only; operational mechanisms not implemented | Independently tested discovery, compilation, falsification, verification, transfer and recombination |
| Android Compose build | IN PROGRESS, latest build unverified | Successful Gradle build |
| Debug APK | BLOCKED pending verified CI artifact | Downloadable APK + package/signature checks |
| Production-signed release APK | BLOCKED pending owner-managed signing secrets | apksigner verification with owner certificate |
| API authentication | Shared bearer token implemented; security validation pending | Auth tests pass and deployment review |
| HTTPS production deployment | Docker Compose template provided; actual TLS deployment not done | Deployed TLS endpoint and certificate verification |
| Physical Android device test | BLOCKED | Installation, launch, network, restart and persistence results |

No PASS is assigned merely because source code exists.
