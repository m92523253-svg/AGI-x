---
title: PROMETHEUS ZeroGPU Worker
emoji: 🧠
colorFrom: blue
colorTo: purple
sdk: gradio
app_file: app.py
python_version: "3.12"
pinned: false
---

# PROMETHEUS ZeroGPU inference worker

This Space provides a small, bounded GPU inference endpoint for PROMETHEUS.
It does **not** host the complete RSI supervisor and does not execute
repository patches or Docker workloads.

## Hardware and account requirements

1. Use a Hugging Face personal account in good standing with verified email.
2. Free personal accounts older than 30 days can host up to two ZeroGPU Spaces.
3. Select **ZeroGPU** as the Space hardware in Settings.
4. ZeroGPU Spaces require the Gradio SDK.
5. Free accounts currently receive a small daily GPU quota (documented as
   five minutes). This is suitable for smoke tests and occasional inference,
   not continuous model serving.

## Model

Default: `Qwen/Qwen2.5-Coder-1.5B-Instruct`.

Set `PROMETHEUS_MODEL_ID` in Space Variables to change the model. The worker
loads weights at startup and requests a GPU only while `generate_json` runs.

## Create the Space

Create a new Space under your personal Hugging Face account (not the
AGIXResearch organization unless that organization has an eligible paid plan):

- SDK: Gradio
- Hardware: ZeroGPU
- Visibility: Private is recommended
- Upload the files from this directory: `app.py`, `requirements.txt`,
  and this `README.md`.

No phone number is part of the published ZeroGPU hosting eligibility criteria;
the documented free-account criteria are account standing, verified email,
and account age. Hugging Face may still apply separate account-security checks.

## Calling the worker

The Gradio API function is `/generate_json`, with two string inputs:
`system_prompt` and `user_prompt`. A caller can use `gradio_client.Client`
and `predict(..., api_name="/generate_json")`.

For a private Space, keep a Hugging Face **read** token in the calling
environment's secret store (for example, a GitHub Actions secret named
`HF_TOKEN`). Never commit tokens or paste them into source code.

## PROMETHEUS integration boundary

The existing RSI runner uses an Ollama-compatible `/api/chat` client and
requires Docker for isolated tests. This Space exposes a Gradio function, not
an Ollama HTTP endpoint. A provider adapter is required before the RSI engine
can call it. The controller, SQLite memory, Git history, baseline checks,
and Docker sandbox should remain on the persistent CPU/controller side.

## Validation checklist

- Space builds successfully.
- Settings show ZeroGPU hardware.
- A short JSON prompt completes through `/generate_json`.
- Private-space access works using a read token stored as a secret.
- GPU allocation and quota usage are visible in the Space logs.
- No credentials are present in repository files or logs.
