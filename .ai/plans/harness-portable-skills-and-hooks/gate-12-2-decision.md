# Gate 12.2 decision

Status: **GO**, with the build items below carried into phases 1, 3, and 4. No open unknowns remain.

Inputs:

- [prototype-hooks-report.md](prototype-hooks-report.md) (X1, X2, X3, X4, X6)
- [prototype-stub-harness-report.md](prototype-stub-harness-report.md) (X5 setup)
- [break-detection-findings.md](break-detection-findings.md) (X7)
- An independent review of all three reports. It re-ran X1, X2, X3, the symlink holes, the stub checker, and the Copilot cache claim.

## Owner answers

| # | Question | Owner answer |
|---|---|---|
| O1 | Can X2 and X3 pass on static `ps-5.1` checks plus Linux ps-7? | Yes. Accept static checks. Windows runs stay in phase F. |
| O2 | Python core for steer? | No. The goal is native PowerShell and bash hooks. Steer gets a `.sh` and a `.ps1`. |
| O3 | `run.fallback_exec` for ox-vibesec on Devin | Ignore ox-vibesec for now. Drop `fallback_exec` from the schema. |
| O4 | Open issues for the defects | Yes: #271, #272, #273. |
| O5 | X5 stub harness `quill` | "We do not support quill." No fake harness. |
| O7 | X5 dry run with a fresh agent | No. A static check is enough. Each harness `GUIDE.md` must state exactly which structure is required, and the checker verifies the folder against it. Dynamic testing is overkill. |
| O6 | Codex `personal-instructions` on `resume` | No. Instructions are added once, at session start. The generated matcher `startup\|clear\|compact` is correct. |

## Gate rows

| # | Result | Gate | What closes it |
|---|---|---|---|
| X1 | 15 differences, each with a fix (verified). | Go after 2 items | Change the steer recap script to accept `--harness claude`. The Codex `resume` difference is a fix (O6). |
| X2 | 66 of 67 pass on bash and ps-7 (verified). `ps-5.1` static check: 0 problems. | Go (O1) | Fix `session-start.ps1` `USERPROFILE` fallback in phase 3. |
| X3 | Linux ps-7 median 381 to 487 ms, max 577 ms, limit 2500 ms (verified). | Go (O1) | Phase F measures Windows and the Codex double start. |
| X4 | Native `.sh` and `.ps1` (O2). ps-7 path check: about 400 ms per call, 16 of 16 attack cases agree. | Go | Port steer to `.ps1` in phase 3. Fix #271 in the shared path primitive first. |
| X5 | Redefined (O7): a static check, no dry run. The prototype checker passes with every field set to `"x"`, so it is not yet strict enough. | Go, build in phase 4 | Checker fix C5: required sections have bodies, no placeholder values, and the required structure comes from each `GUIDE.md`. Delete the dry-run brief and the `add-harness` dry-run step. |
| X6 | No-go as prototyped. | Go after the generic additions, without `fallback_exec` (O3) | Add the matcher `any`, `post-tool-use-failure`, Copilot `subagent`, and `run.interpreter` to the schema. |
| X7 | R-no-go (verified). | Go | Apply edits E1 to E9 from the findings. |

## Conflicts to fix in the plan

| # | Conflict | Proposed fix |
|---|---|---|
| K1 | R removes `checked` dates. The stub checker H3 requires them. | R wins (owner rule on staleness). Remove `checked` from H3, the template, and C5. |
| K2 | "No per-harness code" has no stated scope for smoke and capture scripts. | Scope the rule to detectors and checks, as the handoff states. Smoke and capture may keep per-harness code. |

## Issues

- #271 steer: directory symlinks inside `.ai/` bypass the Markdown guard.
- #272 copilot: pinned CLI version is not used when a newer cached package exists.
- #273 codex: `commandWindows` entries with a quoted path fail in PowerShell.
