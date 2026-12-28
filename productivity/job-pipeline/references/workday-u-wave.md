---
name: workday-u-wave
description: "Workday u-wave React application wizard: trusted-keystroke commits, shadow roots, proof, disclosures."
version: 1
author: Hermes (job-pipeline)
license: internal
metadata:
  hermes:
    tags: [browser-automation, ats, workday, react, cdp]
    related_skills: [job-pipeline]
---

# Workday u-wave Wizard Automation (Workday external careers, e.g. NVIDIA)

Workday's public application wizard is a React web-component stack (u-wave). The governing insight: **field validation on step advance reads React state, not DOM values** — anything filled via native value setters looks complete but fails at Review. Rules:

## Commit mechanics
- Inputs and buttons live in shadow roots; field `name` attributes regenerate per render — target fields by label text or DOM order, never by cached name.
- Commit required fields with TRUSTED keystrokes: CDP `DOM.focus` on the backendNodeId (pierce=True), `Input.insertText`, then Enter or Tab keydown/keyup. Native value setter + input/change dispatch is only acceptable for payload serialization when a named input exists; validation will still see it as empty (Review shows "No Response" or "Invalid URL" for fields filled that way).
- For React buttons (Save and Continue), element-level `el.click()` commits even when coordinate-based trusted clicks miss — shadow-DOM buttons report wrong viewport coordinates. Never click blind coordinates without a screenshot verification first.
- Combobox/listbox widgets (country, state, phone device type): trusted-click to open, then trusted-click a visible option, or ArrowDown+Enter keyboard navigation; verify the committed chip/value container, not the raw input value.
- Consent/required checkboxes need a trusted Space keydown, same as Greenhouse.

## Date fields
- Work-history dates are unnamed plain text inputs (MM / YYYY). Within one entry block, DOM order is From-MM, From-YY, To-MM, To-YY. Their initial values are random — retype every date field; do not trust the rendered default.

## LinkedIn URL field
- Rejects trailing slashes; must be committed by trusted per-char insertText + Tab, otherwise validation reports invalid even though the DOM value looks correct.

## Voluntary disclosures
- Self-identification sections (gender, veteran, ethnicity) are often labeled optional but are required-gated blocks. Default to "Decline to State" / "I do not wish to self-identify" — never guess demographics. Work-authorization/sponsorship questions are legal attestations: get the user's answer via clarify; only proceed with resume-established facts on timeout per the standing best-judgement rule.

## Uploads and proof
- Resume input is `input[type=file]` in a shadow root; attach via CDP `DOM.setFileInputFiles` on the backendNodeId (pdf/docx only).
- Install a fetch/XHR proof interceptor BEFORE advancing steps: proof of submission is the application POST response carrying `referenceNumber`/`applicationId`; page text alone is never proof. Keep the interceptor in the same page context through submit.
- Captcha gate protocol unchanged: detect `iframe[src*=captcha]` (shadow-aware) before submit, never interact.

## Access
- Workday careers pages return Cloudflare 403/429 to headless — run headful (DISPLAY=:0) for anything beyond a plain job page fetch, and prefer the already-persistent browser profile for sign-in continuity.
