# Ashby adapter quirks (jobs.ashbyhq.com application forms)

Form shape (single-page React app, no server-side form — post-load wait is mandatory):
- Name is ONE combined input (`_systemfield_name`, label "First and Last Legal Name") — full name, not first/last.
- Email, phone, GitHub, LinkedIn Profile, Portfolio (optional; LinkedIn may be required on some postings). Resume attaches to `input#_systemfield_resume` via the file-chooser path.
- Work-authorization radio group has no ids — select by aria-label/label text matching /yes/ and NOT /future/.
- Submit button text "Submit Application".

Order that works:
1. Navigate, wait for hydration (~8s).
2. Fill pass (FILL_JS + RULES).
3. Attach resume via file chooser; WAIT for the upload POST (graphql ApiSetFormValue / ApiAutofillApplicationFormWithUploadedResume) before proceeding.
4. Re-run the fill pass — the autofill re-render resets React-controlled values set via native setter (observed: LinkedIn field blanked after upload).
5. Wait for a captcha token if the provider is present; if none appears, do not click submit.
6. Click submit, wait ~15s, proof = confirmation/reference text + a submit POST. Record POSTs as evidence.

Gate reality: Ashby gates submit behind reCAPTCHA Enterprise. An automated client that scores as a bot never gets a token and the submit POST never fires — no amount of fill work changes this. Standard launch flags only; no fingerprint spoofing escalation. When it consistently fails, mark unconfirmed, confirm nothing was submitted via the POST log, and hand the one-click submit to the user with the exact field values. Ashby itself is fine headless for filling/inspection (no Cloudflare wall); the login/auth wall is only an issue on LinkedIn pages.