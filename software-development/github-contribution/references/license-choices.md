# License decision table

Read when a repo is public but carries no license, or when the owner is deciding what contribution means.

**First, the fact:** `private:false` + `license:null` = publicly *visible*, legally all rights reserved. It is not open source. Any contribution policy written on top of it is unenforceable until a license exists.

| License | Use it when | Cost |
|---|---|---|
| MIT | Hobby-scale, single author, the value is zero friction and attribution. No obligations on the owner. | Forks may stay closed; no patent grant. |
| Apache-2.0 | Real patent exposure, or contributions under a corporate umbrella. | NOTICE file, longer text. |
| MPL-2.0 | Copyleft limited to the file, so a fork can mix proprietary and open parts. | Splits attribution per file. |
| GPL-3.0 | Copyleft, but only on **distribution**. | A program that runs as a hosted service is never distributed — hosted forks can stay closed. |
| AGPL-3.0 | Copyleft that must reach a hosted service — the network-use trigger. Choose only when back-flow of improvements is the actual goal. | Obligations on anyone running it for others; conflicts with private deploy boxes and private review loops. |

Two carve-outs that licenses do not handle well, and need a README note instead:
- **Character content** (persona files, prompt files, curated lists) is not code. State that it is not licensed for reuse.
- **Secrets and runtime state** — never covered; the repo must stay excluded from any license claim over `.env`, logs, and generated data.

Procedure: recommend one, name the alternative and the reason the alternative exists, then stop — the choice is the owner's sign-off, not the contributor's. Write CONTRIBUTING.md only after the license question is settled; it inherits the policy, it does not create one.
