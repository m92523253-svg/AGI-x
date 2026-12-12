# Live transfer experiment trigger

This file intentionally triggers the live unseen-task/model-transfer workflow on the feature branch.

The workflow runs separate holdout tasks against two Ollama model versions. If the repository has an OpenAI API key configured as an Actions secret, it also adds an OpenAI model arm. It explicitly allows the run to proceed without verified procedural memory; in that case the cross-session memory-transfer holdout is omitted and must not be claimed as tested.

Inspect the uploaded raw artifact and checksum before making any transfer or capability claims.


A second live run is triggered after replacing the adapter bootstrap with direct provider construction and immutable Ollama digest resolution.

The workflow now installs the pinned AGI-X runtime archive before launching live adapters.
