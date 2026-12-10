# Phase P prototype report: hooks half (gates X1, X2, X3, X4, X6)

Branch: `prototype/phase-p-hooks`, based on `develop` at `fbb567a`. Throwaway. Do not merge.
Scope: table 12.1 rows `personal-instructions`, `shunt`, `steer`, `pstack` `session-start`. The stub harness (X5) and research R (X7) are not in this report.
Prototype code: `.ai/prototypes/phase-p-hooks/`. Host: Linux x64, 4 cores, idle (`top`: 97.5% idle). PowerShell 7.6.11 from `mise install powershell@7.6.11`. `mise.toml` is not changed.

Labels: **M** = measured in this run. **I** = inferred from code or docs. **G** = guess.

## 1. Gate results

| # | Result | Go / No-go / Unknown | Evidence |
|---|---|---|---|
| X1 | The generator writes 11 hook manifests for the 3 plugins. 5 files are byte-equal to the current files (M). The other 6 files have 15 differences. Each difference is in table 2 with its fix (M). The generator needs 7 facts that `harness.json` does not hold; they are in `harness-overlay.json` (M). | Go | `python3 .ai/prototypes/phase-p-hooks/generate_hook_manifests.py --diff` prints `TOTAL 15`. Specs: `specs/*.plugin.spec.json`, valid against `schemas/plugin-spec.schema.json` (`check-jsonschema` 0.40.0: 3/3 ok). |
| X2 | Contract runner and 19 cases (3 hooks). 67 runs: 66 pass, 1 fail (M). bash and ps-7 give the same stdout and exit code in 31 of 32 pairs (M). The 1 fail is a real defect in the current `pstack` `session-start.ps1`: it reads `$env:USERPROFILE`, which is null on Linux and macOS, so it exits 1 when `CODEX_HOME` is not set (M). `ps-5.1`: not measured (no Windows host). Static checks only: PSScriptAnalyzer 1.25.0 `PSUseCompatibleSyntax`, `PSUseCompatibleCommands`, `PSUseCompatibleTypes` (5.1 profile) give 0 findings on 5 `.ps1`/`.psm1` files, and 0 non-ASCII bytes (M). The same rules flag 3 of 3 seeded 7-only constructs (`??`, ternary, `-AsHashtable`), so the check runs (M). | Go for `bash` and `ps-7` on Linux. Unknown for `ps-5.1`. | `python3 .ai/prototypes/phase-p-hooks/contract_tests.py --pwsh <pwsh>`; `pwsh -File .ai/prototypes/phase-p-hooks/static/Test-Ps51Static.ps1 -ModulePath <dir> -Path <files>`; `pwsh -File .ai/prototypes/phase-p-hooks/primitives/Test-ReadHookInput.ps1 -Repo .` (7/7 path cases pass, M). |
| X3 | Smallest hook timeout in all current manifests: 5 s (22 `timeout` and 7 `timeoutSec` entries) (M). Gate limit: 50% = 2500 ms. ps-7 on Linux, 30 interleaved runs per side, 2 sessions (M). Real hooks: `session-start.ps1` median 346 to 364 ms; `check-file-size.ps1` with `HookIO.psm1` median 466 to 472 ms, p90 504 to 546 ms, max 577 ms. Bare `pwsh -Command exit 0`: median 176 to 190 ms. bash equivalents: 4 ms and 30 to 31 ms. 0 errors in 480 runs; each run checks its output (M). Limiter: CPU. CPU time is equal to or more than wall time (228 ms CPU for a 183 ms bare start). The first built-in module autoload (`Join-Path`, `ConvertFrom-Json`) adds about 130 ms (M). Windows `ps-5.1` and `ps-7`: not measured. Windows start is probably slower (Defender scan, .NET Framework for 5.1) (G). The `risks.md` guess of 0.3 to 1 s is correct for Linux ps-7 (M). | Go on Linux ps-7 (max 577 ms = 12% of 5 s). Unknown on Windows. | `python3 .ai/prototypes/phase-p-hooks/bench/hook_start_time.py <pwsh> 30`; `python3 .ai/prototypes/phase-p-hooks/bench/pwsh_cost_split.py <pwsh> 11`; `grep -rhoE '"(timeout\|timeoutSec)": *[0-9]+' plugins --include='*hooks*.json'`. |
| X4 | Three forms of `hook_in_project_scratch`: the real steer bash code (`in_project_allowed`, extracted with `sed` at run time), a Python core, and `Test-HookScratchPath` in `HookIO.psm1`. Parity on 16 attack cases (7 from table 10.2, 9 new): 16 of 16 agree (M). Start time per call, median of 30: bash 7 ms, Python 25 ms, ps-7 389 to 404 ms (M). Lines of the path logic, without comments and blank lines: bash 33, Python 40, PowerShell 44 (M). Full steer today: 530 lines of bash and awk without comments, plus 221 lines of `hook-json.awk` (M). Decision: Python core with thin `.sh` and `.ps1` launchers. Reasons: (1) one implementation gives `ps-5.1` parity by construction, and CI cannot run 5.1 before phase F (I); (2) a `.ps1` port of 530 lines doubles the logic that can drift (risk row 1) (I); (3) start time is lower than a `.ps1` port (M). Cost: steer gets a runtime requirement, `python >=3.11` (I). | Go: Python core. | `python3 .ai/prototypes/phase-p-hooks/scratch-path/attack_cases.py <pwsh>`; bench rows `scratch path: *`. |
| X6 | Field inventory of all 23 committed hook manifests: 33 field shapes (M). The prototype schema expresses all shapes used by the 3 prototype plugins (M, through X1). Across all plugins, 5 shapes need a generic addition (table 4) (I). No shape needs a plugin-specific escape hatch (I). 2 plugins (`pstack`, `ox-vibesec` Claude) have manifests from upstream; the current generator does not write them (M, `scripts/generate-plugin-manifests.py` line 52 to 58 and 220). | No-go for the schema as prototyped. Go after the 5 additions in table 4. | `python3 .ai/prototypes/phase-p-hooks/inventory_hook_fields.py .` |

## 2. X1 differences: generated vs current manifests

| File | Path | Current | Generated | Count | Class | Fix |
|---|---|---|---|---|---|---|
| `personal-instructions`, `shunt`, `steer` `codex-hooks.json` | `commandWindows` | `"${PLUGIN_ROOT}/hooks/run-hook.cmd" args` | `& "${PLUGIN_ROOT}/hooks/run-hook.cmd" args` | 5 | Bug fix | Keep generated. M: `pwsh -NoProfile -Command '"/tmp/run-hook.cmd" inject_instructions.sh --harness codex'` gives `ParserError: Unexpected token 'inject_instructions.sh'`. With `&` it parses. The 5.1 grammar is the same (I). |
| `personal-instructions/hooks/codex-hooks.json` | `SessionStart[0,1].matcher` | none (fires on all sources) | `startup\|clear\|compact` | 2 | Behavior change | Owner decision. Generated form matches Claude: no inject on `resume`. If Codex must inject on `resume`, add `resume` to the spec `source` for both. |
| `shunt/hooks/claude-hooks.json` | `command` | no `--harness` | `--harness claude` | 2 | No-op | Keep generated. The script default is `claude` (I, `check-file-size` line 34). |
| `shunt/hooks/claude-hooks.json` | `timeout` | none (Claude default 600 s) | `5` | 2 | Fix | Keep generated. Same as the other 3 harnesses. |
| `shunt/hooks/claude-hooks.json` | `PreToolUse[1].matcher` | `Bash` | `Bash\|PowerShell` | 1 | Fix (phase 0 finding) | Keep generated. The script parses `cat`/`head`/`tail` only, so most PowerShell reads pass (I). |
| `steer/hooks/claude-hooks.json` | `PreToolUse[0].matcher` | `Write\|Edit\|MultiEdit` | `Write\|Edit` | 1 | Fix (phase 0 finding) | Keep generated. `MultiEdit` does not exist in 2.1.332. |
| `steer/hooks/claude-hooks.json` | `Stop` `command` | no `--harness` | `--harness claude` | 1 | Breaks recap | Change the script before phase 2: `--harness claude` must take the transcript path. Today `--harness` goes to `stop_recap`, which has no `claude` branch, so the recap stops on Claude (I, `opus_5_reduce_output.sh` lines 106 to 134). |
| `steer/hooks.json` (Devin) | `UserPromptSubmit` `command` | JSON with `hookEventName` | JSON without `hookEventName` | 1 | Profile gap | Add `"with": {"hookSpecificOutput.hookEventName": "<event>"}` to the Devin context envelope, or accept. Devin facts are doc-only. |

Byte-equal (M): `personal-instructions` `claude-hooks.json` and `copilot-hooks.json`; `shunt` `copilot-hooks.json` and `hooks.json` (Devin, with the root-search loop); `steer` `copilot-hooks.json`.

## 3. Primitives against the phase 0 differences

| Phase 0 difference | Handled? | Evidence | Plan change |
|---|---|---|---|
| Copilot `toolArgs.path`, not `tool_input.file_path` | Yes, in `Read-HookInput` | M: `Test-ReadHookInput.ps1` passes for Copilot `view`, `edit`, and the Claude-format fixture. M: Copilot shunt cases pass on ps-7. | `hook_read_input` returns `file_paths` (a list), not `tool_input.file_path`. Read `path` only for file tools: Claude `Glob`/`Grep` also send `path`, a search folder (M). |
| Codex `commandWindows` needs `& "..."` | Yes, in the generator, not in a primitive | M: parse error without `&` (table 2). | Add a per-harness Windows command template to `harness.json`. |
| `apply_patch` replaces `edit`/`create` | Yes, in `Read-HookInput` | M: paths from patch text for Codex (`tool_input.command`) and Copilot (`toolArgs` string): 2 of 2. | Add patch-path extraction to the primitive table. Patch paths are relative; resolve them against `cwd`. |
| Claude `PowerShell` tool matcher | Yes, in the generator, from the profile | M: generated matcher `Bash\|PowerShell` (table 2). | None for primitives. Hooks that parse shell text need PowerShell cases (I). |
| Stop fires more than once per prompt | No | Not prototyped. | Add a primitive that marks a turn as done (key: session and turn or prompt ID, state in the config home). Add a contract case "second Stop in one turn is silent". |
| Claude has no per-OS command field | No | I: `harnesses/claude/GUIDE.md` line 87. The generator stops with `NotImplementedError` for a Claude hook with PowerShell shells. | Decide the Claude Windows form before phase 3. Option: Claude keeps `bash` through Git Bash, and its `shells` for Claude is `bash` only. |

## 4. X6: schema additions for the other plugins

| Shape in use | Plugin | Needed addition (generic) |
|---|---|---|
| Script run directly, not through `bash` (`"${CLAUDE_PLUGIN_ROOT}/hooks/ox"`) | `ox-vibesec` | `run.interpreter`: `bash` (default) or `direct`. |
| Matcher `""` or `"*"` on tool and subagent events | `ox-vibesec`, `codebase-memory` | Tool class `any` with a matcher in each profile, or omit the matcher. |
| Event `PostToolUseFailure` | `ox-vibesec` | Add `post-tool-use-failure` to the Claude profile `events`. |
| Copilot `task` in a matcher | `pstack` | Add `subagent` to the Copilot profile `tool_matchers`. |
| Devin fallback to a program on `PATH` (`ox-vibesec-hook`) | `ox-vibesec` | `run.fallback_exec`, or drop the fallback. |
| Exec form `command` + `args` | `codebase-memory` | Schema has `run.exec` + `args` (M). The generator does not emit `args` yet. |
| Python launcher with a missing-runtime notice | `pstack` | Schema has `run.runtime: python`. Generator not built (I). |

## 5. Path attack cases (X4 detail)

All 3 forms give the same answer in 16 of 16 cases (M). 4 cases do not match the expected answer:

| Input | Expected | All 3 forms | Meaning |
|---|---|---|---|
| `.ai/..%2F..%2Fetc%2Fpasswd` | outside (table 10.2) | inside | The table is wrong. No layer URL-decodes the path, so this is a file name inside `.ai/` (I). Change the row to "inside". |
| `.ai/dirlink/x.md`, where `.ai/dirlink` links to a folder outside any repo | outside | inside | Defect in current steer. `git -C` fails, and the fallback compares the lexical path (M). Writes go outside the project. |
| `.ai/repolink/x.md`, where `.ai/repolink` links to another repo's `.ai/` | outside | inside | Defect in current steer. `--show-prefix` is relative to the other repo (M). |
| `.ai` (the folder) | outside | inside | Low impact. The payload check accepts only `.md`, `.markdown`, `.mdx` (I). |

## 6. Plan changes

| # | File | Change | From |
|---|---|---|---|
| 1 | `harness-folders.md`, phase 1 schema | Add these `harness.json` fields: `manifest_root`, `manifest_extra`, `entry_shape`, `source_matcher`, `status_message_field`, a Windows command template, `plain_text_context_events`. Today they are in `harness-overlay.json`. | X1 |
| 2 | `design-decisions.md` 4.2 | Change `hooks[].source` and `hooks[].event` to the prototype shape: `run` (`script` + `args` with `{harness}`, or `exec`, or `context_text`), `tools` (tool classes), `status_message`. Add the 5 generic additions in table 4. | X1, X6 |
| 3 | `design-decisions.md` D1 | Say that upstream-owned manifests (`pstack`, `ox-vibesec` Claude) are not generated. Contract tests still cover them. | X6 |
| 4 | `steer` before phase 2 | `opus_5_reduce_output.sh` must accept `--harness claude`. | X1 |
| 5 | `hook-primitives.md` | `hook_read_input` returns a list of file paths from `file_path`, `path` (file tools only), or patch text. Add a Stop-once primitive. | Section 3 |
| 6 | `tests.md` 10.2 | Change the `%2F` row to "inside". Add the `dirlink`, `repolink`, backslash, and missing-parent rows. Open an issue for the 2 symlink defects in steer. | X4 |
| 7 | `design-decisions.md` 4.3, fixtures | Fixtures use different placeholders (`<scratch>/workspace`, `<CWD>`) and file names. The cases need regex `rewrite` to target one file. Add fixed placeholders `<CWD>` and `<TARGET>` to every fixture. Devin has no fixtures, so contract tests skip Devin. | X2 |
| 8 | `phases.md` 12.3 | Rows 6 and 7 (`steer`): Python core, `shells` `bash`, `ps-5.1`, `ps-7`, `requires.runtimes.python`. | X4 |
| 9 | `risks.md` | Replace the start-time guess: Linux ps-7 measured 346 to 472 ms median per real hook, max 577 ms. Windows not measured. Keep `.ps1` thin: the first built-in module autoload costs about 130 ms. | X3 |
| 10 | `pstack` `session-start.ps1` | Fall back to `$HOME` when `USERPROFILE` is null, so the `ps-7` contract case passes on Linux. Its Codex `commandWindows` starts `powershell.exe -File` from inside a PowerShell `-Command`, so Windows pays 2 PowerShell starts (I). | X2, X3 |
| 11 | `design-decisions.md` 4.4, Claude | Decide the Claude Windows form (no per-OS command field). | Section 3 |
| 12 | `tests.md` 10, row 5 | Static 5.1 rules do not find runtime differences, for example the 5.1 console input encoding for non-ASCII stdin (G). Keep the phase F Windows run. | X2 |

## 7. Not done

| Item | Reason |
|---|---|
| `ps-5.1` runs and Windows timing | No Windows host. |
| Bash `hook-io.sh` primitives | The contract runner runs the current bash hooks. Only the PowerShell primitives are prototyped. |
| Full `.ps1` or Python port of steer | X4 compares the path primitive only. Full-port line counts are not measured. |
| Generator for `pstack`, `ox-vibesec`, `codebase-memory`, `skills`, `mpocock` | X6 is a field mapping (I), not a generated diff. |
| Cold start after a page-cache drop | Not measured. The first run of each side is in the sample. |
