---
name: strata-sub-agent
description: "Use when big code work risks context bloat. Runs sub-agent."
version: 1.0.0
author: the user + Hermes Agent
license: MIT
platforms: [linux, windows]
metadata:
  hermes:
    tags: [orchestration, strata, sub-agent, context-management, software-development]
---

# Strata Sub-Agent Delegation

Primary agent = Architect. Heavy, isolated code work (refactoring, bug fixes, function
generation, log analysis) runs in a clean 16k-context sub-agent on the local Strata
endpoint instead of filling the 96k orchestrator window.

## When to use
- User asks to refactor a file, fix a bug, generate a complex function/module, or analyze
  a long error log, and the work is self-contained (input + expected output clear).
- Do NOT delegate when the task needs live tool access (running tests, writing files,
  browsing): the sub-agent has no tools. Keep those in the orchestrator.

## Orchestrator rules (enforced)
1. Do not write extensive new boilerplate blocks directly in orchestrator context.
2. Refactor/bug-fix/complex-module requests -> call the native tool `delegate_sub_task`
   (registered by the `strata-subagent` plugin).
3. Isolate only the relevant file state or error logs as `code_context` — never the whole
   project map. The sub-agent sees only what you pass.
4. The sub-agent has NO tool access and no memory; its output is a proposal/diff, not a
   verified write. Verify it against the project before committing to the workspace.
5. If `delegate_sub_task` is unavailable (plugin not loaded / Strata down), run the script
   directly: `python3 <skill_dir>/scripts/sub_agent_delegate.py '{"task": "...", "code_context": "..."}'`

## Tool contract
delegate_sub_task(task, code_context) -> {"status": "success", "sub_agent_output": "..."}
On failure: {"status": "error", "message": "..."}.

## Runtime facts (verified 2026-11-11)
- Endpoint: http://127.0.0.1:8080/v1/chat/completions (Strata; Ollama :11434 is off).
- Live model id changes on every llamaswap — query `GET http://127.0.0.1:8080/v1/models` for it; never hardcode an id. Env overrides: HERMES_STRATA_URL, HERMES_STRATA_MODEL.
- Per-request options.num_ctx=16384 and temperature=0.2 are accepted by Strata
  (llama.cpp-style `options` extension, confirmed via live response).
- Sub-agent window is destroyed after each call: fully stateless, one shot per task.
- Strata serves exactly ONE model at a time. Hermes cron resolves the model from
  providers.strata.default_model; if llamaswap rotates to a different GGUF at fire time,
  cron fails with HTTP 404 'model not loaded'. Check /v1/models before re-running a failed
  cron. the user controls which model Strata serves manually and declined an automatic swap guard (2026-12-20). Two-key ritual on every rotation: `hermes config set model.default <live-id>` AND `hermes config set providers.strata.default_model <live-id>` — both must equal the live /v1/models id — then keep providers.strata.models in sync. Skipping it caused repeated cron HTTP 404 'model not loaded' failures (2026-12-20/24/25).

## Layout
- scripts/sub_agent_delegate.py — single implementation (CLI + tool handler share it).
- templates/tool_schema.json — the tool manifest the plugin loads at register time.
- Plugin: ~/.hermes/plugins/strata-subagent/ (must be in plugins.enabled).