# Live-source probe recipe (read-only, headless)

Prove a suspected crash/validation path against the live file, never against a paraphrase or a remembered reconstruction.

## Recipe

1. Read the test harness first and copy its stub environment exactly: DOM/renderer stubs, devicePixelRatio, storage stub, clock, and how the harness obtains the library. A vendored UMD build often does not set `globalThis`, so load it through `vm.createContext` + `runInContext` as the harness does — `require` will succeed while the namespace stays undefined.
2. Read the target file from disk (or `git show branch:file` into scratch for a PR branch), wrap the body with `new Function`, and export the functions under test.
3. Resolve the actual names before calling: `grep -n "^function \|^const "` plus `grep -n "window\."`. Test shims are often the only bridge between a module and the caller, so a name carried from memory can be wrong, and the mistake only surfaces when the call runs.
4. Inject the failure state the guard claims to handle, then call the function. Run the same probe per branch, on identical inputs, so differences are attributable.
5. Re-run after every patch — a replacement block that drops a declaration the surrounding code uses fails at first use, not at patch time.
6. Report the reachable path and the already-safe path separately. "It throws headlessly" is not the same claim as "the guard fixes an observed crash".

## Turning a probe into a per-input-shape test

When a finding becomes a test, the harness's single hardcoded boot has to be factored into a `boot(env)` call so the same app string runs once per injected input value (a storage/param shape table). Without that, a stub that always returns the same value can never exercise the path.

- Assert per iteration and record results inside the loop. Shared mock objects (the element/stub registry) retain the LAST assignment across boots, so a summary printed after the loop misreports every earlier case.
- Aliases captured from globals before a re-boot are stale — `const ride = window.__test` still points at the first instance. Read the live global inside the loop, or take the instance from the boot itself.

## Pitfalls

- Promise rejections are not caught by try/catch without `await`; a synchronous-throw stub proves the code path, not the runtime trigger.
- Check what the input source can produce before crediting a guard: `JSON.parse` cannot yield NaN/Infinity, so guards for those are only reachable from in-process values.
- Compare reported metrics to approved budgets only after reading the harness's own computation — totals that include sub-populations look like breaches.
- For render cost, measure effective visibility (walk the parent chain): instancing hides source groups, so children are invisible by inheritance and a naive `o.visible` traverse overcounts draw calls. Count the shadow pass separately, and label every count as a proxy — `renderer.info.render.calls` is 0 headless, and a headless CPU figure never translates into a frame rate.
- Keep probe scratch separate from the repo tree; check branches out transiently for per-branch runs and return to a clean tree before reporting.
