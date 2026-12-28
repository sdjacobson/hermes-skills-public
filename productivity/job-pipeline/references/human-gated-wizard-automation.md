---
version: 1
author: Hermes (job-pipeline)
license: internal
tags: [browser-automation, ats, playwright]
related_skills: [job-pipeline]
---

# Human-Gated Wizard Automation (captcha/code-gated ATS portals)

When an application wizard needs a human step (hCaptcha checkbox, emailed code), the agent automates everything except the human gate — size the run for that gate:

- Oracle Cloud CandidateExperience is shadow-DOM Web Components: inputs, buttons, and the hidden `h-captcha-response` input live inside shadow roots. Form-fill scans, button scans, and captcha-token checks must pierce `element.shadowRoot` recursively — a top-level `document.querySelectorAll` misses them, so the wizard appears stuck (`act=None` / `captcha=None`) even when solved.
- The hCaptcha checkbox renders in a cross-origin iframe and cannot be clicked or read from page context. Detect solve by the `h-captcha-response`/`g-recaptcha-response` input VALUE appearing (length > 40), then click Next from the main document.
- Size the step loop by iteration count, not wall-clock alone — a human's solve consumes iterations fast: allow 100+ iterations, poll ~10s on captcha-wait steps vs ~5s on active steps.
- A wizard page can transiently report no matching Next button (form still loading). Re-poll before widening button matchers; widen only when the same page repeatedly matches nothing.
- If a watch-pattern notification reports earlier matches suppressed by rate limit, poll the process output once to read all lines — the suppressed lines often hold the real progress (step jumps, uploads).

Process management around persistent browser profiles:
- `pkill -f PATTERN` matches its own command line (the pattern is in pgrep/pkill's own argv) and kills the calling shell. Use `pgrep -af PATTERN | grep -v pgrep` to list pids, then kill them individually.
- Remove `<profile>/SingletonLock` after killing a Chrome instance bound to a Playwright persistent profile — otherwise `launch_persistent_context` attaches to the stale session ("Opening in existing browser session") and exits.
- When a notification batch arrives while busy, treat it as one batch and answer once: preserve failures and actionable results, skip duplicates of already-handled state.
