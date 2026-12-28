---
name: repetition-detection-guard
description: "Use when Repetition Detected fires. Constants are hardcoded."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [hermes, repetition, guard, strata, tuning]
    related_skills: [hermes-agent]
---

## When to Use

A "Response Stopped — Repetition Detected" message appears, or a decision about the guard's thresholds comes up.

# Repetition Detection Guard

Use when a "Repetition Detected" stop or the guard's behavior comes up.

## Facts (verified from source, 2026-12-10)

- Hermes' "Response Stopped — Repetition Detected" is raised by `agent/repetition_guard.py` (constants in that module; copy in `agent/turn_truncation.py::repetition_copy`).
- No config.yaml key and no env var — thresholds are hardcoded module constants; tuning means patching the source (may revert on `hermes update`). Constants load at import time, so a running process keeps old values until restart.
- Default thresholds: `MIN_FRAGMENT_LENGTH=400`, `_REPEAT_WINDOW=60`, `_MIN_REPEAT_COUNT=5`, `_DOMINANCE_RATIO=0.5`, `STOP_PATH_MIN_CHARS=16_000` (first stream check; RunawayStreamWatch), stream tail `4 * STOP_PATH_MIN_CHARS`; cut within ~130k chars of a loop start.
- It is a runaway-output guard, not a model-quality check: legitimate long repeats ("say X 50 times", batch rows) stay under the stop-path threshold and are delivered.
- the user's patched values (2026-12-10, moderate): STOP_PATH_MIN_CHARS=40_000, _DOMINANCE_RATIO=0.7, _MIN_REPEAT_COUNT=8. Patch is global — affects all models including delegation subagents.
- Behavior-side knob on Strata: the run config's `sampling` block (repetition_penalty, frequency_penalty, presence_penalty, penalty_last_n, plus temperature/top_p/top_k/min_p/seed; `repeat_penalty`/`repeat_last_n` are aliases) is the ONLY lever when the client sends no sampling fields and the profile's arch has no model-card entry — check both before blaming the guard. Resolution order and engine defaults: see the `blackwell-local-inference` skill (Strata setup reference). A config edit applies at the next launch of that engine; `POST /settings` is the only path that changes a running server and needs the user's consent. Confirm what the engine actually received from the engine log's GEN line, not from the config file — and write the block where the launcher reads from (the model config or the launch-preset record), because the run config and `*.choices.json` in the launch folder are the outputs of the last run and do not drive the next launch.

## Reading a fire (verified 2026-12-11 by feeding constructed samples through the module)

At the user's constants a stream-watch fire needs one 60-char window covering >=70% of a >=40k-char fragment AND <=50% distinct lines. Distinct batch rows sharing a 60-char prefix do not fire; a dominated-but-distinct block does not; only true echo loops fire. So repeated fires at these thresholds are genuine loops — fix loop incidence (server penalty + thinking effort), not the threshold.

- Zero guard fires during a garbage incident is NOT proof the thresholds were loosened — classify the failure mode first. The guard only sees echo loops (dominant block, <=50% distinct lines); high-entropy degradation — multilingual word salad, near-100% distinct lines — is structurally invisible at ANY threshold. Confirm the output shape before blaming the constants.

- Size the penalty window to the loop unit, not to the model: thinking loops run in units of 100-500 tokens, so the engine default 64 and a 256 window cannot see them — use ≥512, and 1024 for a long echo. `frequency_penalty` is additive and scales with the repeat count, so it bites harder on a long echo than the multiplicative `repetition_penalty`.
- DRY (`dry_multiplier`) is the strongest anti-loop sampler but is not in the config block's supported keys — reachable only by patching source.
- The interrupt path applies `is_runaway_repetition` WITHOUT the `STOP_PATH_MIN_CHARS` floor, so a long legitimate table of identical separator rows can be dropped there; the stream-watch path respects the floor.
- Constants load at import time — the patch only affects processes started after it.

## Pitfalls

- `tests/agent/test_repetition_guard.py` reads constants dynamically but has hardcoded sample shapes (a `range(5)` sample, a `* 0.5` sample property) — re-check consistency after any threshold change.
- Guard unit tests can't run in Hermes' runtime venv (missing `ruamel`); verify behavior by importing `agent.repetition_guard` directly (stdlib-only) and feeding constructed loop samples.
- Strata `serve/server.py` `model_names()` = config `model_name` + config `aliases`; the `qwen4-35b-a3b-custom-<name>` ids come from `custom: true` variants layered on `base_family`. Set `model_name` equal to `display_name` to collapse duplicate entries; the running process keeps the old name until that model is reloaded. The server answers any requested name, so config-name mismatches only warn, they don't break requests.

## Investigating a garbage-output incident (guard silent)

1. Identify the session via `session_search`, then grep `~/.hermes/logs/agent.log` for the session id: `API call #N` lines give in/out tokens and latency per turn — the first anomalous out-token count marks degradation onset; count `returned error` tool lines for the failed-tool tally. Grep `runaway` for guard fires, not "Repetition Detected" — that user-facing phrasing never appears in the log (the log line is "Stream cut: the reasoning turned into a runaway repetition loop").
2. Establish which engine actually served the request from `launch/<preset>.json` + `launch/<preset>.engine.log` in the Strata launch folder: the engine-started line carries launch time and args including `--max-ctx`. The context number quoted in an engine error (e.g. "leaves no room in the context 196608") plus throughput sanity (~120-150 tok/s for a 35B MoE vs several hundred for a small model) identifies the serving engine — do not assume, since the server answers any requested name.
3. Check amplifiers, which keep a degraded session spinning for hours:
   - `same_tool_failure` warnings fire and are delivered to the model but do NOT force a stop — a degraded model ignores them and keeps looping through count 11+.
   - Compaction routes the summarizer to the same degraded model ("Aux auto-detect: using main provider"): it stalls at the 300s ceiling, commits deterministic fallback summaries that recursively re-embed the garbage, and the protected tail grows until it exceeds the engine context (then a 400 ends the session).
   - "Continue from compressed conversation context ... no human user turn" markers mean the loop ran unaided by user input.
4. Verify data integrity: degenerate calls usually fail as read/search, so stores often survive intact — check the data store state and confirm no garbage files landed on disk.
5. Mitigations to offer: hard-stop on same_tool_failure escalation, cap tool-argument size, route the compaction summarizer to a model different from the main, bound auto-continues without a user turn. Report findings factual and terse, findings-first.
- Restrict grep paths before searching Strata's components tree — bench/prompt fixture corpora there flood the output; search a specific file or a narrow path.
