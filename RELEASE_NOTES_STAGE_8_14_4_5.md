# AGI-X Stage 8.14.4.5 — Dependency-Independent Runtime Persistence

Release version: `2.5.4`

This release removes SQLAlchemy and aiosqlite from the required runtime path and replaces the unavailable Hatchling build backend with Setuptools. The async persistence interface remains compatible with the runtime. See `docs/STAGE_8_14_4_5_DEPENDENCY_INDEPENDENT_RUNTIME.md` for design, tests, and limitations.

Validation from this source tree: 249 passed, 18 pre-existing Python 3.13 multiprocessing deprecation warnings; compileall passed; FastAPI startup/health smoke passed; wheel build passed.

This is not a production deployment or independent two-host interoperability attestation. SQLite remains a local persistence backend.
