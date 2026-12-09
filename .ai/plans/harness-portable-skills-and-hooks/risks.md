# Plan: harness-portable skills, and hooks in bash and PowerShell

## 13. Risks

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| `.sh` and `.ps1` drift in cases with no test | Medium | Wrong behavior on one OS | Review cases like code; one case per branch in the hook |
| `ps-5.1` declared but only statically checked in CI | High | Hook fails on real 5.1 | PSScriptAnalyzer 5.1 rules; run on a Windows host before release; phase F |
| Fixtures go stale after a harness upgrade | High | Contract tests pass, real harness fails | Smoke tests run the pinned CLI; research R decides if CI can detect it ([12.4](break-detection-research.md)) |
| A guide is complete but wrong | Medium | Agents follow wrong steps | Every guide claim has a source (H3); smoke tests check behavior |
| Harness hook schema changes | High | Generated manifests go stale | One profile per harness; recheck on each pinned CLI upgrade |
| PowerShell start time (guess: 0.3 to 1 s, measure in phase 1) | Medium | 5 s timeouts become tight | Measure; keep `.ps1` thin; raise timeout in spec if needed |
| Prototype shows the spec cannot express a hook | Medium | Plan change | Gate X6; revise before phase 1 |

Back to [index](README.md).
