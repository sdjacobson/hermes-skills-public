---
name: wsl-powershell-interop
description: "Use for WSL→PowerShell API calls and CredMgr secrets."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [windows, linux]
metadata:
  hermes:
    tags: [WSL, PowerShell, Windows, Credentials, Interop]
    related_skills: [blackwell-local-inference]
---

# WSL <-> PowerShell Interop

## When to Use

A WSL-side task needs the Windows side: reading Windows Credential Manager, driving an HTTP API through powershell.exe, or exchanging files between /home and C:.

## Rules

1. Paths: PowerShell cannot read WSL paths. Convert every path with `wslpath -w` and pass it as a script parameter; never hardcode the UNC (the distro segment varies — `wslpath -w` reveals it).
2. Script files over `-Command`: anything beyond one line goes in a .ps1 with a `param([string]$X)` block, invoked as `powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$(wslpath -w x.ps1)" -X "$(wslpath -w x)"`. Inline `-Command` with nested quotes breaks on `@`, `$`, and quote characters (parser errors, not runtime errors — fix by moving to a file).
3. Encoding: PS 5.1 defaults to ANSI. Read any file with non-ASCII content via `Get-Content -Raw -Encoding UTF8`; a mangled em-dash/curly-quote is sent to servers and rejected (observed as HTTP 400 with empty body). Keep probe payload files pure ASCII when possible.
4. JSON request bodies: do NOT build them with `ConvertTo-Json` when they embed long strings — observed inflating a 1.6KB prompt body to 431KB, which the server rejects with an empty-body 400. Build JSON in Python (`json.dumps`), write UTF-8 no-BOM (`[Text.UTF8Encoding]::new($false)`), and send from PS: `Invoke-RestMethod -Body (Get-Content -Raw -Encoding UTF8 $file)`.
5. CRLF: PS output arrives carriage-return-terminated; pipe through `tr -d '\r'` before parsing or feeding Linux tools (tokenizers reject CR-suffixed lines).
6. Secrets: read Windows Credential Manager in-process via the CredentialManager module — `$tok = (Get-StoredCredential -Target 'x').GetNetworkCredential().Password` — and use it only inside the PS process. Never echo the value, never pass it through bash env or command lines. When checking a deposit, report length/charset/tail only.
7. Unknown response shapes: capture with `Invoke-WebRequest -UseBasicParsing`, write `$raw.Content` to a file, parse in Python — do not guess field paths through `Invoke-RestMethod` object access.
8. Long calls: set `-TimeoutSec` on the call and a matching tool timeout; reasoning models can take 100+ seconds per call.

## Reasoning-model API quirks

- `message.content` empty + `finish_reason=length` + large `message.reasoning_content` = the model spent the whole token budget on internal reasoning and never answered. Raise max_tokens well above expected answer size (800 tokens produced nothing; 8000 produced a complete answer). Parse `reasoning_content` for diagnosis only — it is not the answer.
- Workers AI classic `/ai/run/<model>` returns empty content for chat models; use the OpenAI-compatible `/ai/v1/chat/completions` endpoint.
- Check `usage.neurons` (or token counts) against the provider free-tier quota BEFORE running batches — reasoning models can burn hundreds of neurons per call.

## Cloud free-tier verdict (data point)

On rubric job-scoring: local Qwen4 10/10 instantly (244 tok/s) beat CF gemma-4-26b-a4b-it (13/15, ~130s, 179 neurons/call, too strict on gray-zone gates); glm-4.7-flash reasoning-looped past 8K tokens without answering. Free tier (10K neurons/day) ~= 55 single-shot calls/day: fits one-shot text utilities only; agentic multi-turn workloads stay local.