"""PROMETHEUS lightweight JSON inference worker for Hugging Face ZeroGPU.

This is an inference worker only. It does not run repository code, Docker,
the RSI supervisor, or persistent background jobs.
"""
from __future__ import annotations

import json
import os
import torch
import gradio as gr
import spaces
from transformers import AutoModelForCausalLM, AutoTokenizer

MODEL_ID = os.getenv("PROMETHEUS_MODEL_ID", "Qwen/Qwen2.5-Coder-1.5B-Instruct")
MAX_INPUT_TOKENS = int(os.getenv("PROMETHEUS_MAX_INPUT_TOKENS", "12000"))
MAX_NEW_TOKENS = int(os.getenv("PROMETHEUS_MAX_NEW_TOKENS", "768"))

# ZeroGPU provides CUDA emulation during app startup so weights can be staged
# on CUDA before a real GPU is allocated to a decorated call.
tokenizer = AutoTokenizer.from_pretrained(MODEL_ID, trust_remote_code=False)
model = AutoModelForCausalLM.from_pretrained(
    MODEL_ID,
    torch_dtype="auto",
    device_map="cuda",
    trust_remote_code=False,
)
model.eval()


@spaces.GPU(duration=120)
def generate_json(system_prompt: str, user_prompt: str) -> str:
    """Generate a JSON-only answer during a bounded GPU allocation."""
    if not system_prompt.strip() or not user_prompt.strip():
        raise gr.Error("Both system and user prompts are required.")

    messages = [
        {"role": "system", "content": system_prompt + "\nReturn only valid JSON."},
        {"role": "user", "content": user_prompt},
    ]
    input_ids = tokenizer.apply_chat_template(
        messages,
        add_generation_prompt=True,
        return_tensors="pt",
        truncation=True,
        max_length=MAX_INPUT_TOKENS,
    ).to(model.device)

    with torch.inference_mode():
        output = model.generate(
            input_ids,
            max_new_tokens=MAX_NEW_TOKENS,
            do_sample=False,
            pad_token_id=tokenizer.eos_token_id,
            eos_token_id=tokenizer.eos_token_id,
        )

    generated = output[0, input_ids.shape[-1]:]
    text = tokenizer.decode(generated, skip_special_tokens=True).strip()
    # Return the raw model response. The caller must parse and validate JSON.
    return text


with gr.Blocks(title="PROMETHEUS ZeroGPU Worker") as demo:
    gr.Markdown(
        "# PROMETHEUS · ZeroGPU inference worker\n"
        "Bounded JSON inference only. Research orchestration and sandboxing "
        "remain outside this Space."
    )
    system_box = gr.Textbox(label="System prompt", lines=5)
    user_box = gr.Textbox(label="User prompt", lines=12)
    output_box = gr.Textbox(label="Model output", lines=14)
    run_button = gr.Button("Run bounded inference", variant="primary")
    run_button.click(
        fn=generate_json,
        inputs=[system_box, user_box],
        outputs=output_box,
        api_name="generate_json",
    )

if __name__ == "__main__":
    demo.launch()
