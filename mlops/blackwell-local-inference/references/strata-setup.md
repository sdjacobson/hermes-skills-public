# Strata Setup Reference

## Installation (Oct 2026, RTX 5080 WSL2)

```bash
cd /home/scott/code && git clone https://github.com/Niko1221/Strata.git
cd Strata && ./setup.sh --check  # verify hardware first
./setup.sh --yes --family qwen --model IQ2_XS --no-start
```

Model data lives in sibling dir: `~/code/Strata-data/` (models, packs, mtp, expert-profile.bin)

## RAM contention with Ollama

Setup compiles engine OK but server fails to start when Ollama model is resident. Symptoms from logs:
- `EngineDied: the engine exited before it was ready` in strata-server.out
- Engine log shows memory guard warning with available RAM too low (e.g. only 19 GiB of 31.3 GiB)

Pattern: user had Ollama running qwen3.6:27b (~9.6 GB RSS). Strata's IQ2_XS needs ~48 GB in low-RAM mode (mmap from disk, GPU holds ~31%). Memory guard kills process before load completes.

FIX sequence:
1. `sudo systemctl stop ollama` (free ~9.6 GB)
2. `nohup ./run-iq2_xs.sh > strata-server.out 2>&1 &`
3. Wait 2-3 min for first boot model load, then `curl http://127.0.0.1:8080/health`

## Hermes config integration

User prefers dual-provider setup (switch, not replace) since Ollama is their active backend:
```yaml
providers:
  strata:
    api: http://127.0.0.1:8080/v1
    default_model: qwen3.8-flash-next-iq2_xs
    models:
      - qwen3.8-flash-next-iq2_xs
    name: Strata
```

Switch active backend by changing `model.default` and `model.provider`.

NOTE: config.yaml is protected from agent patch/write — user must edit manually or via `hermes config set`. The CLI only supports flat key=value, not nested provider entries.

## Launch config editing and restart (Windows-native daemon)

The active daemon is NOT a Windows service — it is a hidden PowerShell process spawned by `strata launch`, managed only through the CLI (`strata launch --status` shows what is serving, `strata launch --stop` ends it; Task Manager is not the control surface).

- **Which file wins at the next `strata launch --preset NAME`:** the preset record `AppData\Roaming\Strata\launch-presets\<name>.json` — its fields (context, kv, mtp, ple, tune, port, `extra`) are what the plan resolves. `AppData\Local\Strata\launch\<name>.json` (the run config, args/args_written/args_derived) and its paired `*.choices.json` are the OUTPUT of the last run, not the input: editing them changes nothing the launcher will resolve, so never report a settings change as landed without running `strata launch --preset NAME --plan` (read-only, prints "Nothing was changed") and reading the value it reports. Profile filenames keep their old context label regardless of the value.
- Persist a setting in the record with `--save-preset NAME` (writes the answers) or `--set KEY=VALUE` (writes into the record's `extra` dict and becomes an argv change at launch); command-line flags alone apply to that start only. Context is displayed as tokens/1024 (128000 prints as 125K, 196608 as 192K) — so a plan line is the check, not the file.
- Derived flags never appear in the plan's command form (`--kv-resident`, RAM-test and tune-derived values), so absence from the plan is not evidence a flag was dropped.
- Settings that survive a later setup run: keys outside `SETUP_KEYS` (exe, args, cwd, tokenizer, model_name, log, lib_dirs, port, backend, env, gpu, host, api_key, draft_vocab, vision, args_written) are carried over — `sampling` and `effort` are in that carried set, so put them in the model config `AppData\Local\Strata\install\strata-<custom_id>.json` for durability, not only in the run config. Hand-added engine flags inside `args` are NOT merged (setup regenerates args, `args_dropped` names them) unless they survive as a `user_args` diff against `args_written`.
- Restart sequence: `strata launch --stop`, free RAM first (stop Ollama — the engine checks available RAM via memory guard before loading), relaunch via the user's launch script or `strata launch` with the saved choices. Engine ready can take up to ~15 min on Windows starts.
- Verify the running engine's cap via `curl http://127.0.0.1:8080/health` (`max_context` field) — Hermes' `model.context_length` does not change what the engine enforces.
- KV memory budgeting at 96k is fine on this box (~13 KB/token int8 KV ≈ 1.3 GB, well inside available RAM); the llama.cpp 16GB-VRAM ceiling rules do not apply to Strata, which mmaps experts from disk.
- `--kv-resident N` is the KV-streaming flag: the context's KV lives in system RAM above N resident cells, so more experts fit in VRAM. Setup emits 32768 when the RAM test passes and ctx >= 65536; the tune arm needs cuda/hip + ctx >= 128k. Cost measured on IQ2_XS at 128K: ~8% slower decode (`--kv-grow` measured +7% instead). Without it, a card-only elastic KV over-subscribes VRAM and the engine takes chunks from the expert cache (thousands of swaps — check the engine log for `kv grows past its budget`).
- PITFALL: setup **strips `--kv-resident` on WSL** ("WSL never streams") — it only applies when the engine runs natively on Windows. Host RAM is what matters, not the RAM WSL sees (this box: WSL reports 31 GB, host has 63.7 GB); the PLE Q8_0 table already locks ~20.3 GB of it.
## Sampling defaults, loop incidence, and what the engine actually receives

- Resolution order per request: the model-card table, then the config's `sampling` block (model config or run config — both are read), then `shared` (the web app's Chat settings), then the request's own fields win. Hermes' main chat path sends NO sampling fields, so it receives only the merged defaults — grep the request builder for `temperature` to confirm rather than assuming the client sets any.
- The card table holds FAMILY arches only. A shape-variant arch name or a config with no `arch` gets NO card defaults, so check the table before assuming family sampling applies to a profile. Then engine defaults apply: temp 0.80, top_k 40, top_p 0.95, min_p 0.05, `penalty_last_n` 64, all penalties disabled, DRY disabled — the regime that produces thinking echo loops.
- Supported `sampling` block keys: temperature, top_p, top_k, min_p, presence_penalty, repetition_penalty (`repeat_penalty` alias), frequency_penalty, penalty_last_n (`repeat_last_n` alias), seed. A bad value refuses to start the server; unknown keys are named and ignored. DRY (`dry_multiplier`) is NOT in the set — source only, not tunable through config.
- A penalty without a window counts over nothing (falls back to 64 tokens). Size the window to the loop unit, not to the model: thinking loops run in units of 100-500 tokens, so ≥512 is the practical floor and 1024 covers a long echo. `frequency_penalty` is additive and scales with the repeat count, so it bites harder on a long echo than the multiplicative `repetition_penalty`.
- The config block is read at startup, so a config-only edit applies at the next launch of that engine; `POST /settings` applies to every client live without a restart and merges AFTER the config block — use it only with the user's consent, since it changes a running server.
- Verify what the engine actually received from the engine log's GEN line (`penalty_repeat=`, `penalty_freq=`, `penalty_last_n=`) — the config file is not proof; absent penalty keys mean the block never reached the engine.
- Hand-added flags survive only as a diff against `args_written` (carried via `user_args`). A flag setup DERIVES — `--kv-resident`, emitted at ctx ≥ 65536 when the RAM test passes — has no choices field, so a rebuild from `*.choices.json` cannot regenerate it; confirm it is carried as a hand edit before claiming an edit survives the next launch.

## Setup behavior notes

- `--no-start` recommended for agents to avoid blocking the shell
- First boot loads 35-55 GB into RAM, PC can freeze for 1-3 min (normal)
- Resumable: running setup again continues from where it stopped
- Model name in config comes from `strata-iq2_xs.json` -> `model_name` field
- No ready-made engine for v0.1.43+ so it always compiles on first run (10-20 min with CUDA 13.2 / Ninja)
- PITFALL: read_file/patch fail on /mnt/c paths longer than ~100 chars (file tools' limit) even though terminal cat works — edit those JSONs via glob+json in execute_code. `hermes config set agent.reasoning_effort` warns 'not a recognized key' but the value lands and is read at runtime.
- PITFALL: when inserting flags into an args array programmatically, insert AFTER the flag+value pair, not between `--kv` and its value — argparse would consume the new flag as the old flag's value.
- Verified 2026-12-23: `strata launch --preset qwen4 --plan` resolves context 125K and `--set kv-resident=4096` from the record's extra dict — editing the extra dict directly is equivalent to `--set`; the plan confirmed it, read-only.

## Model bake-off (challenger vs serving baseline)

Recipe for comparing a challenger model against the currently-served arm on one machine:

- Pre-stage the challenger with `strata install --family F --model TIER --yes --no-start` in a background terminal, logging to a file — the only safe mid-session install path; the daemon keeps serving the agent's own inference.
- Runner = one .ps1 file, detached (a .bat trigger the user double-clicks). Write everything to disk: a log file plus `results\<stamp>\<arm>.json` holding raw outputs, per-prompt checks, and timings — results must survive even if the agent loses connectivity mid-run.
- Per arm: launch (`strata launch --family F --model TIER --tune skip --yes --no-tui`, or `--preset NAME` for the baseline) → bounded /health wait loop → run suite → save JSON. Run the BASELINE arm last and relaunch its saved preset at the end so the machine always ends in the serving configuration.
- Quality suite: fixed prompts, identical per-request sampling on both arms (temperature/top_p/seed/max_tokens in a prompts.json), and answer keys brute-force verified with execute_code BEFORE baking them in — hand-computed keys are routinely wrong. Substring checks score instantly; raw outputs stay for later agent analysis. Include a speed probe per arm for the tok/s side.
- Resolve the model id dynamically (GET /v1/models → data[0].id, fallback 'auto') — ids differ per arm; never hardcode.
- The bake-off itself stops the daemon (pitfall 9): it is a user-triggered handoff, never an in-session action.
- PowerShell pitfalls when scripting this from WSL: `$name:` inside a double-quoted string parses as a scope reference — write `${name}:`; never embed bash loop variables in `powershell -Command` strings (they get mangled) — keep logic in the .ps1 file; syntax-check with `[System.Management.Automation.Language.Parser]::ParseFile` before handing over.
- Check before triggering, always: when asked to trigger the runner, read the log tail and `results/` first — a completed run (`=== bake-off finished ===` marker plus full `<stamp>/` arm JSONs) means report the existing results instead of re-triggering; re-running stops the serving daemon for another 20-30 min to reproduce identical data.
- Result-analysis quirks: arm JSONs carry a UTF-8 BOM (PowerShell `Set-Content -Encoding UTF8`) — parse with `utf-8-sig`, plain `json.load` throws; the runner log mixes UTF-16LE null bytes from Windows CLI output — strip with `tr -d '\000'` before grep/parse or tools treat it as binary.
- Prompts with no check string come back `passed: null` — substring scoring cannot judge them; grade the raw outputs manually against the prompt's own constraint and report automated and manual scores separately, never folded into one number.
- A restore-step error naming the baseline model as 'already serving' is benign when the last arm's model equals the baseline — the end state is exactly what restore wanted. If the arm set ever changes, the runner needs an explicit `strata launch --stop` before restoring, or the restore fails for real.
- Verdict report shape: per-prompt pass/fail per arm, aggregate quality score per arm, decode tok/s (probe plus suite average), winner for agent workloads with raw excerpts for the prompts where the arms diverge; state the single-seed limitation and any context-preset difference between arms as caveats.

## Engine compilation details

Compiled against CUDA 13.2 nvcc, -DCMAKE_CUDA_ARCHITECTURES=120 (sm_120), Ninja backend.
Output binary: `~/code/Strata/engine/strata`
CMake note about CUDA 13.2 on RTX 50: two reports (#892, #968) of garbage output with 13.2.0/13.2.1 nvcc on sm_120 — user has 13.2.78 which may be unaffected. If model responds nonsensically, fallback to CUDA 13.0.
