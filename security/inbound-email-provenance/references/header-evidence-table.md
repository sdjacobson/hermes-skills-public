# What each header proves — and what it doesn't

| Header | Proves | Does NOT prove |
|---|---|---|
| `Authentication-Results` (dkim/spf/dmarc at the receiving MTA) | The message was delivered through infrastructure the From/envelope domain authorized | That the claim in the body is true, or that the sender is a specific person |
| `dkim=pass header.i=@domain` | Signature verified against that domain's published key | Alignment with the visible From — check `dmarc` for alignment |
| `spf=pass` | The connecting IP is permitted for the **envelope** sender (often a bounce/SES domain, not the visible From) | That the visible From matches |
| `dmarc=pass` | Aligned DKIM or SPF against the From domain, plus the domain's published policy (`p=`) | Legitimacy of the record, role, or transaction |
| `Return-Path` | The true envelope sender (bounces go there) | The displayed sender |
| `Received` chain | The host that handed the message to the receiver | Whether that host is the brand's own server — compare to the brand's known sending provider |
| `Cc` / `Reply-To` | Who the sending system attached to the record — usually the human behind it | That the person exists or holds the role claimed |
| `List-Unsubscribe` + `List-Unsubscribe-Post` | Sent via a bulk-mail system with one-click unsubscribe (typical for transactional SaaS) | Consent, entitlement, or legitimacy |
| `Feedback-ID` / `X-SES-Outgoing` | The sending provider and region | The tenant/account that created the record |

Corroborating signals, ranked:
1. A personalized record on the vendor's own tenant whose displayed deadline recomputes from the send timestamp — requires server-side state, so it is the strongest signal the record exists.
2. A named human in `Cc` that resolves to the claimed organization.
3. A body that asks for nothing sensitive (no credentials, no payment, no install) — phishing needs one of those to be worth doing.

Shape that warrants caution regardless of headers: no named role or requisition, no named contact, tight deadline, and a request for identity artifacts. The right response is not refusal but the ask — requisition number, hiring entity, how the candidate was sourced — and no sensitive submission until it is answered.
