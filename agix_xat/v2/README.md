# `agix_xat.v2` — persistent memory and runtime contracts

This package contains the versioned AGI-XAT 2.x data and runtime contracts.

## Components

- `contracts.py`: typed memory records, provenance, confidence, verification state, and lifecycle contracts.
- `memory.py`: memory facade and operations.
- `json_memory.py`: atomic JSON-file backend for modest single-process use.
- `postgres_memory.py`: PostgreSQL backend and transactional persistence paths.
- `memory_lifecycle.py`: episodic/semantic/procedural lifecycle, conflict handling, verification, promotion, and recovery.
- `integrity.py`: record integrity, backup verification, and recovery checks.
- `providers.py`: provider interfaces and adapters.
- `routing.py`: provider/model routing.
- `runtime_bridge.py`: integration boundary between the XAT runtime and memory services.

## Memory states and integrity

Unverified candidate memories are not established knowledge. Provenance, namespace, expiry, verification status, and conflict state must remain explicit. A retrieved record is not automatically trusted or executable. Only code-owned, registered procedures may be injected as an allowlisted method; arbitrary memory text must never become a tool instruction.

The lifecycle tests exercise persistence, namespace isolation, checksums, backup recovery, tampering detection, conflict resolution, and promotion gating. PostgreSQL tests cover transactional behavior against a shared database service; they do not establish physical multi-host partition tolerance or disaster recovery.

## Validation

Run the focused suite from the repository root:

```bash
python -m pytest -q tests/test_xat_v2_*.py
```

For PostgreSQL tests, install the optional `postgres` extra and provide the CI-equivalent PostgreSQL service configuration. SQLite is the preferred single-host concurrent backend; JSON atomic replacement is not a multi-writer distributed store.
