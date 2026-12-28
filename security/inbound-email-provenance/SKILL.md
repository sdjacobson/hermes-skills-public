---
name: inbound-email-provenance
description: "Use when a sender or claim in an email must be verified."
version: 1
tags: [email, headers, dkim, dmarc, verification, trust]
related_skills: [job-pipeline]
---

# Verifying an inbound email's provenance

## When to Use
An unsolicited or ambiguous email drives a decision — an invite, a screening link, an offer, a payment or account request. Two questions are independent and must be answered separately: (1) was this delivered by an authorized sender for the domain, and (2) is the underlying claim (role, requisition, entitlement, transaction) real. A pass on (1) proves nothing about (2); report both.

## Procedure
1. Read the raw headers, not the rendered From line. With the Gmail connector, fetch the message by message id with `format=metadata` and inspect `Authentication-Results`, `Return-Path`, `Received`, `Cc`, `Reply-To`, `List-Unsubscribe`. A display name like "Company via Platform" is not evidence; DKIM/DMARC alignment and the envelope sender are.
2. Quote the three results verbatim: `dkim=pass header.i=@domain`, `spf=pass` (which domain designates which IP), `dmarc=pass` (policy and header.from). A DMARC pass means the send used that domain's authorized infrastructure and cannot be forged by an outside party. A pass on a service domain (sending API, SES bounce domain) is normal for transactional mail and is neither proof nor suspicion on its own.
3. Look for a signal that the record exists server-side: a personalized page on the vendor's real tenant whose displayed deadline recomputes from the send timestamp. Load it read-only — never click, submit, authenticate, or start a timer — and quote what it shows. An outside attacker cannot mint a personalized record on the vendor's own tenant.
4. Identify the actual human: the `Cc` or `Reply-To` address is usually the person attached to the record, not the no-reply sender. Search name variants before concluding a person does not exist — single-letter spelling variants are common, so one exact-spelling miss is not evidence of fraud.
5. Cross-check local records: does any prior contact, row, or submission actually connect this sender to the claimed context? If the only link is a stale, unrelated contact, the honest read is independent sourcing — say that rather than assuming a connection.
6. Then act, in order: ask for the identifying facts (requisition/reference number, the entity, who sourced it and how), keep the ask non-accusatory, and hold anything with consequences — ID photo, live selfie, proctoring permissions, credentials, payments, installs — until the entity is confirmed.

## Report shape
State authenticity and legitimacy as separate verdicts, cite the header results behind the first, and mark the second unresolved when it is. Never report "not phishing" as if it settled the claim.

See references/header-evidence-table.md for what each header does and does not prove.

## Pitfalls
- Do not conclude authenticity from the visible domain or logo alone — the From display name is attacker-controlled and images load from any URL.
- Do not treat "the link looks legitimate" as verification: verify the tenant/host, then read what the page asserts.
- Do not escalate to accusations in the reply. Ask for the requisition and the source; on a genuine record that answer arrives immediately, and the answer is itself the test.
- Drafts only — the user sends. Never fire a reply on their behalf, and answer the equipment/blocking facts plainly rather than implying the user is at fault.
