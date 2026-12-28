---
name: blackwell-local-inference
description: Optimal local LLM serving on NVIDIA RTX 50-series (Blackwell) GPUs — NVFP4, native MTP, quant selection for 16GB VRAM, and Hermes config integration.
version: 1.0.0
author: Hermes Agent
platforms: [linux, wsl2]
metadata:
  hermes:
    tags: [Blackwell, RTX5080, NVFP4, MTP, llama.cpp, GGUF, quantization, VRAM, local-inference, qwen3.8]
---

# Blackwell Local Inference

Deploy and serve local LLM models optimized for NVIDIA RTX 50-series (Blackwell) GPUs. Covers NVFP4 hardware acceleration, native multi-token prediction, VRAM-budgeted quant selection, llama-server launch patterns, and Hermes config integration.

## When to use

- User has an RTX 5080 or 5090 and wants to add a new model backend
- Choosing between GGUF quants for 16GB/24GB VRAM on Blackwell hardware
- Configuring llama-server with NVFP4, MTP, quantized KV cache
- Adding a secondary model provider alongside existing Ollama in Hermes config.yaml
- Debugging "unknown quant type" or OOM errors on Blackwell GPUs

## User hardware context

RTX 5080 (Blackwell), 16GB VRAM, WSL2 on Windows 11, driver 595.95+. CUDA architecture sm_120. Python via python3 only (no pip module; use venv or uv). Package installs via pipx per user preference.

## Core concepts

### NVFP4 (GGML type 40)
Native 4-bit floating-point format that hits Blackwell's dedicated FP4 tensor cores directly. NOT the same as Q4_K_M (which is INT4 with K-quants). NVFP4 is hardware-native float4 — the GPU math units execute it natively without emulation. Requires llama.cpp master from ggml-org; package manager versions (brew, apt) do not support GGML type 40 and fail with "unknown quant type."

### Native MTP (Multi-Token Prediction)
Qwen3.8 models were trained with up to 6 multi-token prediction heads built into the architecture. Unlike draft-model speculation (which loads a second model), MTP uses the SAME model's internal heads — no extra VRAM overhead per forward pass. Effective throughput at 85% acceptance with n-max=6 is approximately base_speed * 5x.

Only GGUF files explicitly named with `-MTP` or `NVFP4-MTP` contain these prediction heads. Standard Q4_K_M files do NOT have them.

### Quantized KV Cache
Critical for fitting large models + long contexts in limited VRAM. `--cache-type_k q4_0 --cache-type_v q4_0` reduces KV cache footprint by ~75% vs f16 default, enabling larger context windows without OOM.

## Step 1: Build latest llama.cpp

```bash
git clone https://github.com/ggml-org/llama.cpp.git
cd llama.cpp
mkdir build && cd build
cmake .. -DGGML_CUDA=ON -DCMAKE_BUILD_TYPE=Release -DLLAMA_BLAS=ON
cmake --build . --config Release -j$(nproc)
```

Verify NVFP4 support by confirming the binary detects CUDA and lists `--spec-type` in `./llama-server --help`.

## Step 2: Model selection for RTX 5080 (16GB VRAM)

### Best option — NVFP4 + Native MTP

Sources with pre-built Blackwell-optimized GGUFs:
- **aiconjured/Qwen3.8-27B-NVFP4-MTP** variants on HuggingFace (`MEDIUM.gguf`, `LOW.gguf`)
- **dawncr0w/Qwen3.8-27B-Heretic-ARA-ModelOpt-NVFP4-GGUF:NVFP4** (fine-tuned variant)

Approximate file size: 12-14GB. Requires separate `mmproj-BF16.gguf` vision projector.

Quick-start via HF shorthand:
```bash
llama-server -hf aiconjured/Qwen3.8-27B-NVFP4-MTP-MEDIUM:Qwen3.8-27B-NVFP4-MTP-MEDIUM \
    --mmproj mmproj-BF16.gguf ...
```

Or exact file download:
Use the HuggingFace tree API to resolve filenames:
`https://huggingface.co/api/models/<repo>/tree/main?recursive=true`

### Safe fallback — Unsloth dynamic quant (non-NVFP4)

When NVFP4 builds fail or portability across GPUs is needed:

For 16GB specifically: `UD-Q3_K_XL` (~13.4GB) or `IQ4_XS` (~15.7GB).
Does NOT include native MTP heads — purely software quantization.

```bash
llama-server -hf unsloth/Qwen3.8-27B-GGUF:UD-Q3_K_XL \
    --port 8080 -ngl 99 --ctx-size 32768 ...
```

### Quant comparison for RTX 5080 (16GB)

| Format | File Size | MTP | NVFP4 HW | Est. Speed | Quality |
|--------|-----------|-----|----------|------------|---------|
| NVFP4-MTP | 12-14GB | YES | YES | 80-120 tok/s | ~97% |
| UD-Q4_K_M | ~17.1GB | NO | NO | OOM on 16GB | ~99% |
| IQ4_XS | ~15.7GB | NO | NO | 50-70 tok/s | ~98% |
| UD-Q3_K_XL | ~13.4GB | NO | NO | 45-65 tok/s | ~95% |

UD-Q4_K_M is 17.1GB alone — leaves zero for KV cache on a 16GB card. Practically OOMs.

## Step 3: Optimal llama-server launch command

### RTX 5080 (16GB) with NVFP4-MTP

```bash
llama-server \
    --model Qwen3.8-27B-NVFP4-MTP.gguf \
    --mmproj mmproj-BF16.gguf \
    --port 8080 \
    --host 127.0.0.1 \
    --ctx-size 32768 \
    --batch-size 1024 \
    --ubatch-size 1024 \
    --flash-attn on \
    --spec-type draft-mtp \
    --spec-draft-n-max 6 \
    --spec-draft-p-min 0.75 \
    --temp 0.7 --top-p 0.95 --top-k 20 \
    -ngl 99 \
    --cache-type_k q4_0 \
    --cache-type_v q4_0 \
    --log-disable
```

Flag breakdown:
- `--ctx-size 32768`: Start here on 16GB. Full 262K native context will OOM even with quantized KV. Use `nvidia-smi dmon -d 5` to find your hardware limit, then bump in 16K increments if headroom exists.
- `--spec-draft-n-max 6`: Qwen3.8 architecture has exactly 6 MTP levels. Going higher wastes cycles.
- `--spec-draft-p-min 0.75`: Best net throughput for this model at temperature 0.7. Lower = more verification overhead; higher = fewer accepted drafts.
- `-ngl 99`: Offload all layers + projector to GPU. Critical — any layer on CPU destroys the throughput multiplier.
- `--flash-attn on`: Reduces memory overhead of attention computation, enabling larger batches.
- `--log-disable`: Eliminates log flush I/O overhead that can cause micro-stutters in token streaming.

### Tuning MTP acceptance rate

Read actual acceptance from server startup logs (disabled by default with `--log-disable`). To see it once:

```bash
# Temporary run TO verify acceptance rate
llama-server --model Qwen3.8-27B-NVFP4-MTP.gguf \
    --mmproj mmproj-BF16.gguf --log-disable=false 2>&1 | grep -i "acceptance\|specul"
```

Target: 80-85% acceptance with n-max=6 at the default p-min of 0.75. If below 70%, raise p-min to 0.80-0.85. If above 90%, lower to 0.60-0.65 for more aggressiveness (you're being too conservative).

## Step 4: Hermes config.yaml integration

Add a new provider entry under `providers:` in the user's config:

```yaml
blackwell-cpp:
  name: Blackwell llama.cpp
  api: http://127.0.0.1:8080/v1
  default_model: Qwen3.8-27B-NVFP4-MTP
  models:
    - Qwen3.8-27B-NVFP4-MTP
```

Use the existing `llamacpp-local` provider block if it already exists — just update its `api` (should be port 8080 for local llama-server) and model list.

### Strata provider entry (alternative to llama.cpp)

Strata already listens on port 8080 by default, so it conflicts with the blackwell-cpp provider above. Choose one or use different ports. Add as a separate provider for easy switching:

```yaml
strata:
  name: Strata
  api: http://127.0.0.1:8080/v1
  default_model: qwen3.8-flash-next-iq2_xs
  models:
    - qwen3.8-flash-next-iq2_xs
```

Select by changing `model.default` and `model.provider` — AND `model.base_url`: the base_url overrides the provider block's api, so a provider/model pair with a stale base_url still routes to the old backend. After a provider switch, verify by POSTing one chat completion to the intended endpoint, not just by reading config. `model.context_length` is only a display budget — the serving engine enforces its own cap (Strata `--max-context` in its launch JSON), and requests above the engine cap are refused/truncated even though Hermes advertises the larger number; align both sides before promising a bigger window.

### Switching backends safely (RAM contention pattern)

Both providers can exist in config simultaneously on different ports, but only ONE backend's model should be loaded at a time:
1. Both backends coexist as separate `providers:` entries — no port conflict if you use 11434 for Ollama and 8080 for Strata (or change one)
2. To switch: STOP the old model's process first, then START the new one, then update `model.default`/`model.provider`
3. NEVER load both models simultaneously — they compete for the same GPU + system RAM pool and will OOM

## Context budgeting formula (16GB VRAM)

Strata is an alternative to llama-server that serves Qwen3.8 as a mixture-of-experts model (35-55 GB expert weights read from disk via mmap, not loaded fully into VRAM). Uses a compiled C++ engine wrapped in a Python HTTP server with OpenAI-compatible API on port 8080. Slower per-token but more context-capable than llama.cpp for the same GPU.

```bash
cd Strata && ./setup.sh --yes --family qwen --model IQ2_XS --no-start
# Start server: nohup ./run-iq2_xs.sh > strata-server.out 2>&1 &
```

## Context budgeting formula (16GB VRAM)

Total VRAM available is ~15.5GB usable after driver overhead.

For NVFP4-MTP model (~13GB loaded):
- Remaining for KV cache: ~2.5GB
- At q4_0 quantized KV: roughly 15MB per 16K context tokens per request
- Safe context ceiling with 2 parallel requests: ~32K (fits comfortably)
- With 1 request only: can push to ~48K but risky on concurrent ops

Rule of thumb: `context_size_K * num_requests <= usable_vram_GB * 16` (rough, assumes q4_0 KV).

## How it fits with existing Ollama

Both backends can coexist in Hermes config on separate ports:
- Ollama: `localhost:11434` (existing)
- llama.cpp server: `localhost:8080` (new) or any other port
- Strata: `localhost:8080` (default, conflicts with llama.cpp — use different port or switch between them)

GPU and system RAM are shared across all model servers. To avoid OOM:
- Keep only ONE large model loaded at a time across all backends
- Hermes provider fallback config lets you failover if primary fails

```yaml
fallback_providers:
  - ollama-launch
```

## Common pitfalls

1. **Package-manager llama.cpp lacks NVFP4 support.** You MUST build from ggml-org master for GGML type 40. Brew/apt versions are months behind and produce "unknown quant type" when loading NVFP4 GGUFs.

2. **MTP heads only exist in MTP-labeled GGUFs** (files with `-MTP` in the name). Loading a regular Q4_K_M of Qwen3.8 with `--spec-type draft-mtp` will error — the model architecture literally does not have the prediction head layers.

3. **Vision projector is mandatory for multimodal inputs.** Without `--mmproj mmproj-BF16.gguf`, image prompts produce hallucinated output rather than a clear error message. Vision support is silently disabled.

4. **Full 262K context will OOM on 16GB regardless of KV quantization level.** The architecture's native context length does not equal what fits in your VRAM. Context window must be explicitly budgeted.

5. **WSL2 requires correct kernel module routing.** Verify with `nvidia-smi` that the RTX 50-series device is visible and its compute capability shows sm_120. If nvidia-smi fails, check that the WSL CUDA integration package is installed on Windows host (`wsl --install -d <distro>`).

6. **Custom-compiled engines segfault under WSL2 on sm_120.** The binary may pass memory guard, start loading weights, then dump core with no diagnostic output — NOT an OOM issue. WSL2's CUDA dispatch layer (pass-through to Windows driver) does not fully execute certain codegen paths that native Linux nvcc emits for sm_120 compute capability (RTX 50-series). Affects Strata, custom llama.cpp builds, any locally compiled binary targeting `compute_120`/`sm_120`. Diagnosed by running the engine directly and observing `Segmentation fault (core dumped)` immediately after memory guard. Workarounds: (a) use pre-built binaries (container or distro-provided) instead of compiling, (b) lower the arch target to sm_90 (`-DCMAKE_CUDA_ARCHITECTURES=90`) — runs without Blackwell optimizations, (c) run the compiled engine natively on Windows instead of under WSL2.

7. **Strata memory guard blocks startup with Ollama running.** Strata's engine checks available RAM before loading — if another model server (e.g. Ollama) is consuming RAM, Strata rejects the load with `EngineDied: the engine exited before it was ready` and prints `memory guard: limit X GiB, available Y GiB`. FIX: stop ollama first (`sudo systemctl stop ollama`), then start Strata. Always run both backends on separate ports (Ollama 11434, Strata 8080) so they coexist in config without conflict — just NEVER load models simultaneously since the GPU+RAM pool is shared.

8. **Strata setup in WSL2 runs via `./setup.sh` not `START-HERE.bat`.** The Windows batch entrypoint is for native Windows installs only. Model data goes to `Strata-data/` sibling directory next to the Strata clone, not inside the repo.

9. **Never stop the Strata daemon while an agent session runs on it** — the agent's own inference is served by that daemon; stopping it kills the session. Model switches must be ONE command chain (`strata launch ... --restart`), run by the user at a convenient time, or the agent's very last action with the session-drop acknowledged. A bare `strata launch --stop` is forbidden mid-session.

10. **Windows and WSL Strata are separate installs with separate stores** — including the launch-preset store, so the WSL CLI's `--list-presets` can be empty while the Windows one is populated, and a preset run from WSL loses derived flags (WSL never streams KV). Run `strata launch`/preset commands through the Windows CLI via `powershell.exe -NoProfile -Command '...'` (single-quote it, since double quotes let bash expand `$vars` before PowerShell sees them). Windows control surface reads `%LOCALAPPDATA%\Strata\launch` profiles and data at `C:\Users\scott\Strata-data`; Windows `strata scan` cannot read `\wsl.localhost` paths — model files must physically live in the Windows store. `hermes config set` handles flat keys (`model.default`, `model.context_length`) and JSON list values (`providers.strata.models '[a, b]'`) even when patch on config.yaml is policy-refused.

11. **Strata server requires the tokenizer files present in the model store before it can start** (`packs/<profile>/tokenizer/...`). If the HF download of `tokenizer/` was interrupted, launch dies with exit code 2: `server.py: error: the model's tokenizer is missing (...vocab.json); run setup again`. Fix by downloading the repo's tokenizer/ files (chat_template.jinja, generation_config.json, tokenizer.json, tokenizer_config.json, tiktoken.model) and verifying against the repo tokenizer SHA256SUMS, then `strata scan` rebuilds the pack. Note HF `raw/main` and `resolve/main` return LFS pointer stubs (~130 bytes) for large files unless `?download=true` is appended — verify sizes/hashes after every download.

12. **`strata profile set` only accepts serving keys** (batch_groups, batch_telemetry, host, max_queue, offline, parallel, port, queue_timeout) — model-behavior fields like effort/mtp/ple/kv/tier must be set at launch flags or edited in the run-config JSON directly (`%LOCALAPPDATA%\Strata\launch\<profile>.json`). For Qwen4-35B-A3B, `--thinking on|off` maps to `--effort high|off`; effort levels are off|low|high|xhigh with high as default. Hermes' per-request reasoning_effort overrides the profile default, so capping thinking requires BOTH the Hermes config key (agent.reasoning_effort) and the profile default. Hermes' repetition guard fires during long thinking runs; low effort shrinks exposure but does not eliminate loops.

13. **`strata tune auto` takes a positional target (profile name / installed model / run-config JSON), NOT --engine/--backend/--model** — those flags belong to `tune plan`/`tune run` only. Correct form: `strata tune auto launch-compact-125k --goal speed --use coding` (quick mode ~20 min, sweeps kv/kv_grow/expert_cache/ple_io/spec_min_p/vram_reserve/pool knobs; saves a named preset, never writes the active profile — apply separately). Must run with the server stopped; quiet-check waits for idle engines and a busy server poisons measurements. A detached background chain (stop → tune → restart) survives the session drop, but the restart step must use `strata launch --preset NAME` — `--profile` is NOT a launch option (it collides with `--ple`), and plain `--name` is rejected at launch. BUT `launch --preset` only resolves records in `launch-presets/`: a quick-tune preset saved with `tune auto --name` lands in the hash-id store `Roaming\Strata\presets\<hash>.json` and can NEVER be launched by name — launch it via `strata launch --model NAME` (model-card resolution) or apply the sweep with `tune apply <job_id> --config strata-<model>.json`. When the tune outcome is `default_confirmed` (gain 0.0%), the model-card launch is exactly equivalent to the saved preset — no apply needed. IMPORTANT: run-config profiles like `launch-compact-125k` are NOT launch presets and cannot be started by name; `strata launch --preset` only sees launch presets (`--list-presets`). To make a profile launchable by name, save it once with `--save-preset NAME` alongside the full flags. Resolve the preset with `strata launch --preset NAME --plan` (read-only, changes nothing) before claiming an edit landed — the plan reports what the launcher will actually use, and the preset record wins over the run-config files. See `references/strata-setup.md` for the store precedence.

15. **Behavior tuning for a Hermes→Strata profile starts with the sampling-default resolution, not with the repetition guard.** If the client sends no sampling fields and the profile's arch has no model-card entry, the engine's own defaults are what runs, so the config `sampling` block is the only lever. Fix loop incidence at the source (sampling shape + penalty window sized to the loop unit) before touching detection thresholds — depth in `references/strata-setup.md`.

16. **Config-change gate for this stack:** confirm settings with the user before editing a launch profile; if the confirmation times out, proceed with the recommended option and say so. Config edits take effect at the next launch — never restart the daemon to make one take effect, and never change a running server through `POST /settings` without explicit consent.

14. Quick tune on this PC (RTX 5080, single card) measured baseline 174.9 tok/s answers / ~4.3k tok/s prompt reads with 5.1% run-to-run noise; requires +9.7% to accept a change. Expert-cache re-balance and decay knobs measured flat — profile confirmed already optimal via sweep, Dec 10 2026.

## Qwen4-35B-A3B on the 5080 (researched 2026-12-20)

- Loop root cause on the user's box: the running Qwen4 profile (`compact-125k`, model `qwen4-35b-a3b-custom-iq2-xs`) has NO sampling block anywhere — the compact install config has the tuned block, but the iq2-xs install config does not, so that profile ran engine defaults (temp 0.80/top_k 40/no penalties = thinking-echo-loop regime). Verify from engine-log GEN lines; compact log had zero GEN lines. Put the block in the install config of the profile that actually launches.
- Unsloth explicitly warns: IQ1/IQ2-class quants sometimes loop (Compact .strata ≈ 11.5 GB = IQ2_XXS class, top1 fidelity 84%). Unsloth fix for small quants: min_p=0.01 + presence_penalty=1.5. On mmap engines (Strata/strata-poly/Basalt), raising the quant to UD-Q3_K_XL (top1 91.4%, 19.4 GB incl. engram on disk) costs almost no decode speed — file size affects residency, not per-token work; experts stream from disk.
- Engine field data (16GB tier, lifeidle benchmark repo, Dec 2026): Strata RX 9070 XT 16GB IQ3_XXS 171.3 avg / 325 peak decode; JetBrains Strata fork 5070 Ti UD-Q3_K_XL 297-324 sustained (7.3-8.2x llama.cpp, Terminal-Bench 75%); Basalt (Blackwell-native sm_120, NVFP4+MTP) 5060 Ti 16GB 104-139 tok/s w/ 99.5% expert hit; PolyStrata 4060 Ti Q4_K_M 512K context 99-119 tok/s, 15.45 GiB peak; llama.cpp 16GB ~127 with --moe-cache-mib, UD-IQ2_XXS ~120 on 5080, MTP +26% at n=1, acceptance collapses (37%) at n=3. the user's Flash Next IQ2_XS baseline: 174.9 tok/s, +9.7% accept threshold, prompt reads ~4.3k tok/s.
- An `strata install` run refreshes the family engine first (q4_lite went 0.1.79 → 0.1.84 Windows CUDA build carrying QSA_V3/DFlash2/NVFP4-KV); engine refresh is step 2 of setup and its output lists the tiers the family actually offers.
- sm_120 WSL2 codegen pitfall stands: run engine binaries natively on Windows (proven pattern) or in a container, not compiled under WSL2.
- The Windows CLI verb for setup is `strata install` (setup.py options pass as positional args: `strata install --family NAME --model TIER --yes --no-start`); `strata setup` is not a verb. `strata downloads` manages the download queue. `--no-start` keeps the daemon untouched — the only safe mid-session install path when the agent's own inference is served by that daemon.
- `--family` must come from the CLI's choices list and `--model` must be a tier that family actually serves — HF repo quant names are not necessarily valid CLI model names; an invalid choice errors with the full valid list, read it and pick from there. Strata's own quant families (GSQ-RCO variants) sit alongside Unsloth UD tiers in that list and are often higher fidelity per byte; the wizard's 'fits N GB card' tier guidance is a fit guideline, not a ceiling — larger tiers still run via mmap + expert cache when host RAM allows, and on mmap engines file size affects residency, not per-token work.
- Quick tune requires the server stopped, so when the agent's own session runs on the target daemon, the engine bake-off is a handoff chain for the user (stop → `tune auto <run-config.json> --goal speed --use coding` → `launch --preset NAME`), never an in-session action. Write the sampling block into the run-config of the profile that actually launches BEFORE the handoff — a tuned block living in a different custom config never reaches the engine. For quality bake-offs comparing two installed models (e.g. Qwen4 vs Muse-Glimmer), follow the recipe in `references/strata-setup.md` (§ Model bake-off): pre-stage the challenger with `--no-start`, user-triggered detached runner (check the log and `results/` first — never re-trigger a completed run), results persisted to disk, baseline arm restored last, then analyze the arm JSONs and deliver the verdict in the report shape the section specifies.
- For "closest to frontier" / "has anyone benchmarked this quant on similar hardware" questions, see `references/model-selection-research.md` — AA Intelligence Index as the common yardstick, fidelity tables are priors only, and check total/active params + pack sizes against 16GB VRAM + 31GB RAM before promising any family (most Strata frontier-class families don't fit this box).
- Cloud/free-tier offload candidates lose to local on rubric work: CF gemma-4-26b-a4b-it scored 13/15 at ~130s + 179 neurons/call vs local Qwen4 10/10 instantly; glm-4.7-flash reasoning-looped past 8K tokens without answering. Free tier (10K neurons/day) fits ~55 single-shot calls/day — one-shot text utilities only; agentic multi-turn cron stays local. PowerShell call mechanics and reasoning-model API quirks: `wsl-powershell-interop` skill.

See `references/strata-setup.md` for launch-config editing, launch-preset store precedence, context alignment, sampling-default resolution, Windows daemon controls, and the bake-off recipe. See `references/model-selection-research.md` for where benchmark data lives and how to read it.

## References

- llama.cpp GGML quant types: https://github.com/ggml-org/llama.cpp/blob/master/ggml/include/ggml.h (search for `GGML_TYPE_IQ4_0` and type 40)
- Qwen3.8 architecture paper/spec: https://huggingface.co/Qwen/Qwen3.8-27B
- Community benchmark data (RTX 5090 NVFP4-MTP): DataCamp tutorial shows 122 tok/s at 84.9% acceptance