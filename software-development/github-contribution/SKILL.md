---
name: github-contribution
description: "GitHub contributions: rights check, fork, scoped PR, verify."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [github, gh-cli, pull-request, workflow, licensing]
    related_skills: [writing-plans, subagent-driven-development, guardrail-enforcement]
---

# Contributing to a GitHub repo

**Core principle:** verify what is actually permitted before stating it — push rights, fork state, and license are API facts, not assumptions.

## Procedure

1. **Check rights first.** `gh auth status` (account + scopes), then `gh api repos/<owner>/<repo>` and read `permissions`, `license`, `private`. `pull:true, push:false` means fork-and-PR only. If the user said "if not, stop" — stop and report; do not quietly switch to the fork route without saying so.
2. **Fork, then add the remote.** `gh repo fork <owner>/<repo> --clone=false` reports whether a fork already exists. It does **not** add a git remote: without `git remote add fork https://github.com/<you>/<repo>` there is no push target, and the push step fails. Check `git remote -v` before pushing. Prove a fork actually exists with `gh repo fork` or a fresh `git fetch fork main` — a stale remote-tracking ref from a deleted fork still satisfies `git rev-parse fork/main` while GitHub returns "Repository not found".
3. **Branch naming.** Read the repo for an existing branch-prefix convention before naming a human branch — a prefix that automated code paths already use makes the change indistinguishable from agent-generated work.
4. **Commit and push to the fork**, then open the PR against the upstream default branch:
   `gh pr create --repo <owner>/<repo> --base main --head <you>:<branch> --title "..." --body-file -`
5. **Read the PR back before reporting success.** `gh pr view <number> --json state,url,headRepositoryOwner,files,additions,deletions` — the enumerated file list is what proves the PR is scoped as claimed. A successful `gh pr create` alone is not proof. With `--repo`, `gh pr view` needs an explicit number/URL argument; a bare `--json` call fails with "argument required when using the --repo flag".

## Scope rules (standing)

- **One finding per PR.** Housekeeping discovered during an audit (dependency pinning, missing CI, dead modules, path/timezone inconsistencies) goes on the todo list, never rides along in the enforcement PR.
- **Never loosen a repo's stated non-negotiables as a side effect of an unrelated change** — not a cap, not a blocked-word list, not a disclosure rule.
- **Policy files are gated on the owner's sign-off.** Decide the recommendation, present the alternative, then stop: LICENSE and CONTRIBUTING.md are not added unilaterally to someone else's repo. `private:false` + `license:null` means publicly visible but all rights reserved — that is *not* open source, and saying "is this open source?" needs that distinction. See `references/license-choices.md` for the decision table.
- **PR body shape:** what the repo claimed vs what was enforced, the shape of the fix (numbered), test counts before/after, and an explicit "deliberately not in this PR" list.
- In that body, cite `path:line` from the committed file and re-read the file after your own edits — a comment or block you inserted above a citation shifts every later line number, so the same PR can quote a line that no longer exists. Count assertions with one stated method (statements, not `grep -c` lines, which both counts lines and misses `assert.equal(` variants) so before/after numbers are comparable.
- If the PR adds a test for a contract the source does not yet honour, state that it is red on main by design, name the merge order, and show both measured runs — upstream baseline red, the same test against the fix branch green — instead of stacking the test branch on that open branch.

## Verification discipline

- Run the suite unpiped and grep the summary:
  `python3 -m unittest discover -s tests > /tmp/t.log 2>&1; echo exit=$?; grep -E '^(Ran|OK|FAILED)' /tmp/t.log`
  The exit code of `cmd | tail` is `tail`'s — a pruned, piped run proves nothing.
- Capture the **baseline** before the first edit, then report before/after counts; a green suite with no captured baseline cannot be claimed as "still green".
- Never rewrite a protected or original file from memory: read the original, reproduce it faithfully, change only the intended assertions, and compare assertion counts before and after. A shortened rewrite reads as weakening the invariant the file exists to protect.
- Before a PR body claims a bug path, demonstrate it against the live source file, not from memory or a hand-copied reconstruction — the live file may differ from what was read earlier. Wrap the file body in `new Function(stubbed-globals, fileBody + ';return {fn};')`, inject the failure state, and call it; the before/after probe output belongs in the body. Inject the failure AFTER the state the guard checks is created — a stub that fails earlier leaves the guard's check null and the probe reports a false 'no crash' on the partial-failure path. If the module declares a name itself, do not pass that name as a stub parameter (declaration collision).
- When the suite's shared mock cannot reach the path a one-line guard fixes, say so in the body's "deliberately not in this PR" list instead of reshaping the shared mock to prove the guard.

## Pitfalls

- Grep the test tree for a symbol **before** moving or deleting it — hand-rolled mocks reimplement the old signature and fail only on the shard you did not run.
- A byte/regex search over one file for a banned library name false-positives on a comment mentioning it and misses an aliased import; parse imports from the AST instead.
- Report the fork/PR as the *path taken*, not as permission granted — `push:false` is still `push:false` after a successful fork.
- `gh pr edit` can fail on the deprecated projects-classic GraphQL path while the branch push already succeeded, so the title/body change may not have applied. Verify with a read-back, and update title/body via `gh api -X PATCH repos/<owner>/<repo>/pulls/<n> -f title=... -F body=@-` which bypasses projectCards.
- Amending a commit that is already pushed on a PR branch rewrites remote history and requires explicit user consent — silence is not consent. Ask before amend + `git push --force-with-lease`.
