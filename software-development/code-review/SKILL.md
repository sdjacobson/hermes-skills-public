---
name: code-review
description: "Senior code review: report, approval gate, then scoped PRs."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [code-review, refactoring, optimization, pull-request]
    related_skills: [github-contribution, writing-plans]
---

# Code review (senior pass)

## When to use

When the user asks for a review/improvement pass on a repo "as a senior developer", or asks to find improvement opportunities that will become PRs. Rules: elegant-but-robust, optimize only where it makes sense, report findings first, open PRs only on approval, split one finding per PR (see github-contribution for PR mechanics and body shape).

## Procedure

1. **Inventory before reading:** line counts per file, test/build harness mechanics, git remote + push rights, repo convention docs (AGENTS.md, PLAN.md, DECISIONS.md, index.yaml). Locate relevant functions before opening large files; skip vendor/minified files unless the task requires them. When the review is framed as a panel of roles, map each role to the repo's delegation/ownership table, state plainly which requested roles have no brief there, and keep each finding inside the owning discipline.
2. **Capture the baseline** — run the suite unpiped, record exit code and summary output, before the first edit. Every later "still green" claim needs this.
3. **Review open PRs by behaviour.** Run the complete suite on main and on every PR branch; byte-identical output proves the PR changes no runtime behaviour, so it is then judged on wording and intent. A comment-only PR is still a finding, not a no-op.
4. **Stay read-only until the report.** Demonstrate suspected crash paths against the LIVE source with a minimal probe (`new Function` wrapping the file body with stubbed globals, returning the function under test, called with the failure state injected). Do not reason from a remembered reconstruction — the live file may differ. Mirror the harness's stub environment **and its per-step call sequence** verbatim — replicating only the exported step function leaves entities frozen and produces plausible-but-invalid numbers. Resolve names by grepping definitions and `window` assignments before calling, run the probe per branch from `git show branch:file`, and re-run after every patch. A probe result that comes back empty or implausible is not evidence: check the call sequence first, and label anything not re-measured as derived, not measured. Recipe and pitfalls, including the per-input-shape test recipe: `references/live-source-probes.md`.
5. **Measure, don't assert, performance.** Time the harness's simulation portion against the runtime budget (ms/step vs frame budget). If the cost is negligible, report "no optimization is justified" explicitly — declining to complicate is a finding, not silence. Cover the render side separately: effective scene visibility, shadow-pass casters, material/geometry/texture counts — reported as draw-call proxies when the renderer is stubbed, never as a frame rate.
6. **Report prioritized**, per finding: location, mechanism, evidence, recommendation, PR plan, and label the evidence as measured-headless, proxy, or playtest-needed; visual findings stay unconfirmed until a real ride. Close with an explicit "deliberately not changed" list (measured perf, fragile-but-fails-loudly hooks, correct fail-fasts, correct-by-construction-but-fragile mappings).
7. **Gate PRs on approval** — ask which findings become PRs, and which ambiguous constants are deliberate tuning vs accidental drift, before touching either.

## Rules

- A constant that duplicates a shared value may be deliberate tuning, not drift — confirm intent before folding it into the shared constant; when confirmed deliberate, mark it with a comment and leave the duplication. A comment-only fix still needs a PR when direct push is unavailable. Each PR includes the regenerated build artifact the harness asserts (e.g. a committed `index.html` when tests assert `html===build()`).
- **Author intent is a fact only when the owner stated it.** Never write 'deliberate'/'intentional' as fact in a comment, commit message, or PR body from a plausible rationale alone — a domain rationale that makes a choice plausible proves eligibility, not a decision. Check session history, memory, and Honcho before asserting intent; otherwise the wording must say intent is unconfirmed. When an earlier assertion was wrong, land the correction with an explicit correction note in the PR body, not a silent reword.
- Fragile-but-loudly-failing seams (string-replace test injection, fail-fast throws under deterministic seeds) are kept — flag them in the report, do not rewrite them.
- Branch from upstream HEAD per PR; never stack findings on top of another open PR.
- Read how the harness computes a reported count before comparing it to an approved budget — a total that silently includes a sub-population reads as a budget breach and sends the review down the wrong path.
- Before crediting a validation guard, check what the data source can actually produce (`JSON.parse` cannot yield NaN or Infinity, so a `typeof === 'number'` check cannot be credited with catching them from storage); report what it does catch, such as non-object payloads and out-of-range values, and whether the fix is a display path or a boot path.
- A try/catch does not catch promise rejections — a method that returns a promise is only caught when awaited. A synchronous-throw injection proves the code path exists, not the browser trigger; say the path is reachable and the trigger unconfirmed, and separate the already-safe case (nulls short-circuit) from the reachable one (partial initialization).
- Quantify an ambiguous duplicated constant before asking the owner to decide: give the behavioural delta at normal operating values, so the choice rests on magnitude as well as intent. When no test asserts agreement between the two, say so — a comment is the only guard.
- Correct-by-construction mappings that depend on two traversals agreeing (instance index against an entity list) are not bugs — flag the invariant with a comment instead of restructuring. Prove it currently holds by counting entries against distinct owners (a one-entry-per-mesh list is not one-entry-per-entity), then name in the comment the change that would break it silently.
