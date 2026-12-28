---
name: guardrail-enforcement
description: "Enforce claimed invariants as mechanism, not prose or grep."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [invariants, guardrails, self-modifying-code, testing, code-review]
    related_skills: [github-contribution, subagent-driven-development, writing-plans]
---

# Enforcing an invariant as mechanism

Use for any codebase where an automated or agent code path can write code that implements or checks the very rules constraining it (self-modifying agents, review bots, plugin systems, policy engines).

**Core principle:** a rule stated in a prompt, a README, or a comment is not enforced. Enforcement is a protected module plus a behavioural test. If the code implementing the invariant is editable by the thing the invariant constrains, the invariant is a claim — audit it as such.

## Detection signal

A repo documents an invariant (CLAUDE.md / CONTRIBUTING / README: "can add checks but can't touch the guardrail files") while:
- the code that implements the rule lives **outside** the protected set, or
- the check for the invariant is a string/regex search over a single file, or
- protection covers named files but not the tests that assert the rule.

## Shape of the fix

1. **Rules as data** in one protected module: a table of `(rule_name, predicate)`, mirroring the prose doc, so a single file is the whole rule set. Callers build a context object and make exactly one call — the single place a judgement happens.
2. **Predicates return the thing that made them fire** (or None), and the engine returns `"<rule>: <thing>"`. Make that string land in an append-only log field. Then never-firing rules become countable from the log instead of guessed at, and the reason is auditable per item.
3. **Predicates read only from the lists they are allowed to look at.** A rule with an empty list cannot fire — that is the legitimate way to exclude a rule for one caller. Order decides *which* reason is reported, never whether something is allowed: every rule must run against every candidate.
4. **Protect every existing test**, not two named files — a change that rewrites the test for a rule is the same as changing the rule. Keep *new* tests allowed so the invariant can gain coverage, and have the diff check distinguish modified from new files, since new files are the escape route.
5. **Replace single-file byte greps with behavioural tests:** scan **every** relevant file (AST or text over the entry points plus the source dir), and assert the **exact public surface** of the choke-point module (`ast.walk` for public `def`/`class` names == an allowlist, with helpers made private). Renaming an attribute defeats a grep but not an export-equality assertion. Re-runnable probe: `scripts/scan_imports.py`.
6. **Make the scan prove it is looking at something** — assert the file count is > 1. A scan that finds nothing proves nothing.
7. **Mutations that happen after the check** (typo injectors, formatting, tag appenders) must run after every check, so nothing downstream can help a bad item slip through.

## Pitfalls

- **Static guard vs lazy import conflict:** keeping a runtime import lazy (so dry runs and tests need no optional dependency) is fine, but the guard must stay static — check declared imports/mentions via AST, and keep the real import inside the choke point. Don't weaken the guard to accommodate the lazy import.
- Before moving helpers out of an entry point, grep the test tree for every symbol call site; mock seams (`module.CONSTANT`, `module._log`, patched model clients) break silently when the signature changes.
- Never rewrite a protected test file from memory — read the original, reproduce it faithfully, change only the intended assertions.
- Two sources of truth for the same state (a live counter that decides an action vs an append-only log that reports it) means the enforcement test can be green while the reported behaviour is wrong. Pick which one is authoritative and protect that one.

## See also

- `scripts/scan_imports.py` — AST import scan for a banned module across a repo, exits non-zero on hits.
- `references/license-choices.md` (github-contribution) — when the audit raises a licensing question, the decision table lives there.
