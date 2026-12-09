# Plan: harness-portable skills, and hooks in bash and PowerShell

## 11. Enforcement

| Mechanism | When | Stops |
|---|---|---|
| Generator `--check` in `mise run ci` | PR, push | Hand-edited manifests; drifted `lib/` copies; stale tool tables; a declared shell with no script; `requires.shells` not equal to the union |
| Schema validation in `mise run ci` | PR, push | Malformed profiles, specs, cases, fixtures |
| `hook-contract-tests.py` in `mise run ci` | PR, push | `.sh` and `.ps1` that behave differently; wrong envelope for a harness |
| `check-harness.py --all` in `mise run ci` | PR, push | A harness with missing guide sections, fixtures, smoke tests, or README row |
| `windows` CI job (`windows-latest`), phase F | PR, push | Breaks only seen on 5.1, pwsh 7, Git Bash, or no-bash hosts |
| Smoke matrix generated from `harnesses/*/harness.json` | PR, push | A new harness with no CI smoke job |
| `lint:skills` task with baseline | PR, push | New skill smells |
| New skill checks: `harness-tools.sh`, `script-portability.sh`, `plugin-root-vars.sh` | CI and edit time | Claude-only tool names outside T2; `.sh` without `compatibility`; root variables in skills |
| `skill-quality-guidance` hook extension | Agent edits `plugins/*/hooks/*` or `harnesses/*` | Edits without guidance; runs the matching contract tests or harness check |

Back to [index](README.md).
