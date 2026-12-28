#!/usr/bin/env python3
"""Strata sub-agent delegate — the single implementation behind the native tool
`delegate_sub_task` (registered by ~/.hermes/plugins/strata-subagent/).

Spawns an isolated, hyper-precise sub-agent in a clean 16k context window on the
local Strata endpoint (OpenAI-compatible chat completions). Usable as a CLI too:

    python3 sub_agent_delegate.py '{"task": "...", "code_context": "..."}'
"""
import json
import os
import sys

import requests

# Live-verified defaults (2026-11-11). Override via env for other hosts.
BASE_URL = os.environ.get("HERMES_STRATA_URL", "http://127.0.0.1:8080/v1").rstrip("/")
MODEL = os.environ.get("HERMES_STRATA_MODEL", "qwen4-35b-a3b-compact")
NUM_CTX = int(os.environ.get("HERMES_STRATA_NUM_CTX", "16384"))
TEMPERATURE = float(os.environ.get("HERMES_STRATA_TEMPERATURE", "0.2"))
TIMEOUT = int(os.environ.get("HERMES_STRATA_TIMEOUT", "120"))

SUB_SYSTEM_PROMPT = (
    "You are an isolated, hyper-precise sub-agent specialized in targeted software execution.\n"
    "CRITICAL: Work only with the context provided. Do not invent boilerplate code from scratch.\n"
    "If the task can be solved by an existing pattern or minimal code modification, output ONLY the diff/solution.\n"
    "Be succinct. Your context will be destroyed immediately after execution.\n"
    "You have no tools and no memory. Output plain text; structured JSON when the task asks for it."
)


def run(task, code_context="", num_ctx=None, temperature=None):
    """Run one isolated sub-agent turn. Returns a dict (tool contract)."""
    if not task or not task.strip():
        return {"status": "error", "message": "task is required"}

    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": SUB_SYSTEM_PROMPT},
            {"role": "user", "content": f"TASK TO EXECUTE:\n{task}\n\nTARGET CODE/FILE CONTEXT:\n{code_context}"},
        ],
        # llama.cpp/Strata honor this `options` extension; per-request num_ctx
        # must be <= the server's max context (96k here), so 16k is safe.
        "options": {
            "num_ctx": num_ctx or NUM_CTX,
            "temperature": temperature if temperature is not None else TEMPERATURE,
        },
    }

    response = requests.post(f"{BASE_URL}/chat/completions", json=payload, timeout=TIMEOUT)
    response.raise_for_status()
    result = response.json()

    choice = (result.get("choices") or [{}])[0]
    message = choice.get("message") or {}
    output_text = message.get("content") or ""
    if not output_text:
        # Some builds return reasoning-only payloads; don't silently swallow them.
        output_text = message.get("reasoning_content") or ""
    if not output_text:
        return {"status": "error", "message": f"empty completion (finish_reason={choice.get('finish_reason')})"}

    return {
        "status": "success",
        "sub_agent_output": output_text,
        "usage": result.get("usage", {}),
    }


def main():
    try:
        # Parse arguments passed from the primary agent's tool call / CLI.
        args = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {}
        print(json.dumps(run(args.get("task", ""), args.get("code_context", ""))))
    except Exception as e:
        print(json.dumps({"status": "error", "message": str(e)}))


if __name__ == "__main__":
    main()
