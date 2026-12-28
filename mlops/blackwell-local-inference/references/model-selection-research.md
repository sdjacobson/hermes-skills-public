# Model selection research

For questions like "has anyone tested this model/quant on similar hardware?" and "what gets closest to frontier within our VRAM budget?":

## Where the data lives

- **GitHub benchmark-matrix repos** — search `<model> benchmarks github`; lifeidle maintains quant×hardware×engine matrices for several models (assets/BENCHMARKS.en.md, assets/unified/quality/data.json). Fetch READMEs via `curl https://raw.githubusercontent.com/<owner>/<repo>/main/README.md` — far more reliable than scraping rendered pages.
- **Unsloth model docs** (unsloth.ai/docs/models/<model>) — UD-quant fidelity tables (Top-1 agreement vs BF16, KLD) per quant tier; the standard for "how much quality does IQ3_S lose".
- **Artificial Analysis** (artificialanalysis.ai) — Intelligence Index v5.x; the common yardstick for comparing local models against frontier scores (frontier ≈ 60+, best hosted open-adjacent ≈ 39, 30-34B class ≈ 22-34).
- **HuggingFace** — model cards + dataset-backed benchmark sets (e.g. community quality suites); search `site:huggingface.co <model> benchmark`.
- **dev.to / blogs** — cross-model comparison write-ups; fetch via curl and strip HTML.
- **Reddit LocalLLaMA** — real-hardware reports, especially 16GB-card quants; search with site:reddit.com/r/LocalLLaMA.

## How to read it

- Fidelity numbers (KLD, Top-1 vs BF16) measure distribution drift, NOT task success — treat as priors only; a same-quant bake-off on the user's own hardware is the real answer.
- Published tables are 1-2 weeks old and protocol-incompatible across repos; never compare numbers across protocols, only within one.
- Dense vs MoE is not an apples-to-apples size comparison: active params drive speed on bandwidth-bound hardware; a dense 30B can score higher on composite indexes yet lose on speed and reasoning benchmarks.
- When the user asks "is X worth switching to", answer with the AA-index delta AND the workload fit (agentic/tool-loop vs reasoning), then state the recommendation plainly.

## Strata stable enumeration

Strata's supported models are not only what's installed: list `AppData\Local\Strata\components\control\<ver>\strata_control\*_family.py` (hy4, inkling, ling32, nemochonk, qwen4, glimmer) and `data\*-sources.json` for repos/releases. Before recommending a family, check its total/active params and pack sizes against 16GB VRAM + 31GB RAM — most frontier-class families (Hy4-Flash 220B, DSV4.1-Flash 552B, Ling-3.2-Air ~120B) don't fit this box; the in-budget ceiling is ~30-35B class.