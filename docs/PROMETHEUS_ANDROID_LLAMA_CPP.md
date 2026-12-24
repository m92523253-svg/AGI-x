# Local Android inference with llama.cpp

PROMETHEUS now has an OpenAI-compatible provider adapter. This gives the Android app or a Linux RSI host a path to use a local GGUF model through llama.cpp instead of Ollama or a hosted NVIDIA-branded endpoint.

## Build llama.cpp in Termux

Use Termux from its official project distribution or F-Droid. Start CPU-only; enable Vulkan acceleration only after confirming the device has a working Vulkan driver.

    pkg update && pkg upgrade -y
    pkg install git cmake clang libandroid-spawn
    git clone --depth 1 https://github.com/ggml-org/llama.cpp ~/llama.cpp
    cmake -S ~/llama.cpp -B ~/llama.cpp/build -DCMAKE_BUILD_TYPE=Release -DGGML_NATIVE=OFF
    cmake --build ~/llama.cpp/build --config Release -j2 --target llama-server

Download a GGUF model sized for the device's available RAM. Start with a small quantized model and a 4096-token context; increase only after measuring memory and thermal behavior.

    mkdir -p ~/models
    # Place your chosen .gguf model in ~/models/
    ~/llama.cpp/build/bin/llama-server \
      -m ~/models/model.gguf \
      -c 4096 \
      --host 127.0.0.1 \
      --port 8080 \
      --parallel 1

The server's OpenAI-compatible chat endpoint is `/v1/chat/completions`.

## Configure PROMETHEUS

For the PROMETHEUS RSI backend, which uses a base URL:

    RSI_PROVIDER=openai_compatible
    RSI_API_BASE=http://127.0.0.1:8080/v1
    RSI_MODEL=<the-model-name-reported-by-your-server>
    RSI_API_KEY=

For the generated Android app's **Model setup → Endpoint** field, use the full chat-completions URL:

    http://127.0.0.1:8080/v1/chat/completions

Set the app's model field to the server model name. If the app and server run on the same phone, loopback is appropriate. For a separate Linux host, bind to a private interface only and require an API key, for example add `--host 0.0.0.0 --api-key "$LLAMA_API_KEY"` and set `RSI_API_KEY=$LLAMA_API_KEY` in the backend or the app's API-key field. Restrict the port with the phone's firewall/router to a trusted LAN. Do not expose an unauthenticated inference server to the public internet. Use a TLS/authenticated reverse proxy if remote access is required.

The provider adapter supports `RSI_PROVIDER=ollama` (default) and `RSI_PROVIDER=openai_compatible`. The same `generate_json` interface is used by the proposer, critic and all 15 specialist roles.

## Runtime boundary

The Android phone can host local inference and the app can call it. The full autonomous RSI supervisor still expects a persistent Linux environment with Docker for network-disabled candidate testing. Termux alone is not treated as an equivalent sandbox. Use the GitHub Actions supervisor or the included Linux systemd service for continuous RSI execution, and use the phone as a local inference server only when the host can securely reach it.

This path is CPU-first and optional; the hosted GitHub Actions workflow remains explicitly configured for Ollama/Qwen2.5-Coder 7B.
