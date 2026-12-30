# Build notes for orchestrator F: linters, shell rules, reference files

This file is for the agent that builds items 5, 5a, 6, and 8. Nothing is built. All facts are from the branch `claude/guard-guidance` at `7e0cde5c`, and from tests on 2026-12-30. **[T]** = tested here. **[N]** = not tested.

The list of the rules is in `shell-guidance-recommendations.md`. Build only the rules that the user selected.

## Decisions of the user

- Code smells do not block. A finding gives guidance.
- Opengrep detects, and a finding gives the guidance of the linked rule. Opengrep is for all code-quality rules, not only for shells. The guard does not use it.
- Opengrep is required. The hook does not install it: it gives guidance, and the agent asks the user first.
- A path or text from an agent is untrusted input.
- **The shell guidance is for script files that an agent creates or changes.** It is not for commands in the shell tool. The block and the guidance for a long program inside a command are out.
- **ShellCheck checks Bash and sh, not Opengrep.** The user, on the recommendation to use ShellCheck for Bash and sh and to keep Opengrep for the other languages: "That's perfectly fine. Um, we can keep open grep as an option. But that's fine if we don't have a good way to use it. We can just drop it for these checks." Ask the user if "option" also changes the earlier decision that Opengrep is required.
- **Open:** PSScriptAnalyzer for PowerShell. Recommended: yes. See "Linters for the shells".
- **Open:** the form of the link. See the next section.

## The link between a rule and its detection

**Recommendation:** the guidance file names the Opengrep rule ID in its `detectors:` line, and the Opengrep rule has the ID of the guidance. This agrees with the recommendation of the main orchestrator.

```text
id: cs.async.no-blocking
detectors: opengrep:cs.async.no-blocking
```

I found no reason to put the detection rule in the guidance file. Reasons against it:

- `parseRule` in `rule-files.mjs` reads one `key: value` on each line. An Opengrep rule is nested YAML, and Node has no YAML parser.
- Opengrep reads rule files. The hook would have to make one from many guidance files for each run.
- `opengrep validate` and `opengrep test` work directly on a rule file.

**Two limits of "the same ID"**

- An ID can occur only one time. If a guidance for several languages needs a different pattern for each, add a suffix, such as `all.x.y-bash`. `detectors` is a list, so it can name them all.
- Add a test: each `opengrep:` ID has one rule, and each Opengrep rule has one guidance file.

## Item 5a: how a finding becomes guidance

1. After a write, run Opengrep one time on the file, with `hooks/code-quality/opengrep-rules.yaml`.
2. Keep only the hits on lines that the agent wrote. `hitsOfChanges` in `edit-code-quality.mjs` does this now for the block rules.
3. The agent does not have the rule yet: send the rule text and the place, and record the rule as sent. The agent has it: send only the ID and the place.
4. Report the same line with the same rule one time for each agent. Clear this record at `compact` and `clear`, as for `sent-guidelines-*`.
5. Return `context`, not `deny`. Each adapter has `additionalContext` after a tool call. Proposal only, no code exists.

`findBrokenRules` now filters on `severity: block`. Ruff and ESLint must keep that filter. If not, the `warn` rules with a `ruff:` detector start to run too, and nobody asked for that.

### First set: 8 existing rules with no detector now

| Rule | Method | Result [T] |
|---|---|---|
| `cs.typing.no-dynamic` | Pattern | Sample correct. No hit in Serilog |
| `cs.async.no-blocking` | Pattern: `$X.Wait()`, `$X.GetAwaiter().GetResult()`, `$F(...).Result` | 6 hits in Serilog, all correct. It found 6 of 12 text matches |
| `ts.enum.no-enum` | Text search. The pattern `enum $E { ... }` does not parse | 6 hits in zod, all correct |
| `ts.object.no-delete` | Pattern: `delete $X.$Y`, `delete $X[$Y]` | 60 hits in zod, 5 read, all correct |
| `py.typing.ignore-needs-reason` | Text search | Sample correct |
| `gd.async.await` | Text search | Sample correct |
| `gd.null.truthiness` | Text search | 285 hits in GUT, 5 read, all correct |
| `gd.node.no-parent-chains` | Text search | Sample correct |

Left out after a test: `cs.field.no-public` (343 hits, most of them properties), `cs.string.interpolation` (also finds a format with a culture), `gd.comment.no-body-comments` (661 hits in one project). `ts.typing.no-any` has an ESLint detector now.

## Linters for the shells

A finding gives guidance and does not block. The link is the same as for the other linters, for example `detectors: shellcheck:SC2155`. If a linter is missing, the agent still gets the guidance text.

### ShellCheck, for Bash and sh: decided

| Subject | Fact |
|---|---|
| Coverage | 8 of the 9 recommended smells. `bash.version.portable` is only in part. Not `bash.status.pipe` **[T]**. The codes are in the other file |
| Compared with Opengrep | Opengrep found 4 of 9, with text searches. Those four rules are dropped |
| Speed and size | 0.02 s for a small script. 8 MB **[T]** |
| Output | `-f json1`. Exit code 1 when there are findings, so read the JSON **[T]** |
| Wrong hit | SC2094 on `grep version setup.py > version` **[T]** |
| zsh and fish | Not supported. Give it only `bash` files. A `.sh` file with a zsh `#!` line gives only the error SC1071 **[T]** |
| Codes | Use only the codes that a guidance file names. The other findings are out of scope |

### PSScriptAnalyzer, for PowerShell: recommended

It is the linter of the PowerShell team, with 75 rules. My search found no different one that is maintained.

| Subject | Fact |
|---|---|
| Built-in rules | 1 of the 6 recommended smells by default, and a second one with `PSUseCompatibleSyntax` for 5.1 **[T]** |
| Custom rules | 3 more with the prototype below, so 5 of 6. Not `ps.status.native-command` **[T]** |
| Wrong hits | None in one small correct sample. The prototype has no larger test **[N]** |
| Speed | About 0.6 s for each file, with the start of PowerShell **[T]** |
| Needs | `pwsh` or `powershell`, and the module `PSScriptAnalyzer` from the PowerShell Gallery. Windows PowerShell 5.1 was not tested **[N]** |
| Rule of `AGENTS.md` | A hook part can use a different language if the project has its toolchain. A project with `.ps1` files normally has PowerShell |
| Custom rules and built-in rules together | `-CustomRulePath <file> -IncludeDefaultRules` **[T]** |

The prototype, for the builder. It is not product code:

```powershell
using namespace System.Management.Automation.Language
using namespace Microsoft.Windows.PowerShell.ScriptAnalyzer.Generic
function New-Finding($Ast, $Rule) {
    [DiagnosticRecord]@{ Message = $Rule; Extent = $Ast.Extent; RuleName = $Rule; Severity = 'Warning' }
}
function Get-Command2($Ast) { $Ast.FindAll({ $args[0] -is [CommandAst] }, $true) }
function Measure-VariablePath {
    [OutputType([DiagnosticRecord[]])] param([Parameter(Mandatory)][ScriptBlockAst]$ScriptBlockAst)
    if ($ScriptBlockAst.Parent) { return }
    foreach ($c in Get-Command2 $ScriptBlockAst) {
        if ($c.GetCommandName() -notmatch '^(Get-Content|Remove-Item|Copy-Item|Move-Item|Test-Path|Get-Item)$') { continue }
        $e = $c.CommandElements
        $hasLiteral = $e | Where-Object { $_ -is [CommandParameterAst] -and $_.ParameterName -like 'Lit*' }
        $hasVariable = $e | Where-Object { $_ -is [VariableExpressionAst] }
        if ($hasVariable -and -not $hasLiteral) { New-Finding $c 'ps.path.literal' }
    }
}
function Measure-TryWithoutStop {
    [OutputType([DiagnosticRecord[]])] param([Parameter(Mandatory)][ScriptBlockAst]$ScriptBlockAst)
    if ($ScriptBlockAst.Parent) { return }
    if ($ScriptBlockAst.Extent.Text -match '(?m)^\s*\$ErrorActionPreference\s*=\s*.Stop') { return }
    foreach ($t in $ScriptBlockAst.FindAll({ $args[0] -is [TryStatementAst] }, $true)) {
        foreach ($c in Get-Command2 $t.Body) {
            if ($c.GetCommandName() -match '^\w+-\w+$' -and $c.Extent.Text -notmatch '-ErrorAction|-EA') { New-Finding $c 'ps.error.action-stop' }
        }
    }
}
function Measure-DeleteEmptyVariable {
    [OutputType([DiagnosticRecord[]])] param([Parameter(Mandatory)][ScriptBlockAst]$ScriptBlockAst)
    if ($ScriptBlockAst.Parent) { return }
    foreach ($c in Get-Command2 $ScriptBlockAst) {
        if ($c.GetCommandName() -eq 'Remove-Item' -and $c.Extent.Text -match '-Rec' -and $c.Extent.Text -match '"\$[\w:]+[\\/]') { New-Finding $c 'ps.variable.undefined' }
    }
}
Export-ModuleMember -Function Measure-*
```

## Opengrep 2.2.0: facts and traps

| Subject | Fact |
|---|---|
| Speed | 0.13 s for one file, 1.2 s for 248 files **[T]** |
| Languages | Bash, C#, Python, JavaScript, TypeScript have a parser. GDScript, PowerShell, fish, zsh, xonsh do not **[T]** |
| GDScript | Use `languages: [generic]`, `pattern-regex`, and `paths: {include: ['*.gd']}` **[T]** |
| **Rule ID** | `check_id` gets the folder path of the rule file as a prefix, such as `cfg.sub.cs.async.no-blocking`. With the current directory at the folder of the rule file, and a relative `--config`, there is no prefix **[T]** |
| **`>` in a Bash pattern** | It is ignored. `$C ... $F > $F` gave 9,849 hits in 248 files. Use a text search **[T]** |
| Quotes in Bash | A pattern does not see the difference between `$x` and `"$x"` **[T]** |
| `declare`, `local` with options | `declare -A ...` and `local ...` find nothing as patterns **[T]** |
| `x=$(cmd)` and `local x=$(cmd)` | The pattern `local $X=$(...)` also finds the first form **[T]** |
| Rule with a syntax error | The rule is skipped, and the other rules run. **The exit code is 2, but the JSON has the results.** Read the JSON for each exit code, and run `opengrep validate` in a test **[T]** |
| Partial read | 52 of 248 scripts were read only in part. A pattern has no hit in the other part. A text search does **[T]** |
| File types | `.zsh` and `.fish` are skipped. So are `.ksh`, `.bats`, and other shell extensions, and a script with no extension and no execute permission. **Add `--scan-unknown-extensions`:** with it, all of these gave the hit **[T]** |
| File names | A full path with a space, or with a name that starts with `-`, works **[T]** |
| `# nosemgrep` | Stops the finding on that line **[T]** |
| Exit code | 0 also when there are findings. Read the JSON **[T]** |
| Network | Use a local `--config` only. `auto` and `p/...` download rules. `SEMGREP_SEND_METRICS=off` was set in all tests. That no request is sent was not examined **[N]** |
| Windows, macOS, ARM | **[N]** |

### Get Opengrep

- **Official command:** `curl -fsSL https://raw.githubusercontent.com/opengrep/opengrep/main/install.sh | bash`. On Windows: `irm https://raw.githubusercontent.com/opengrep/opengrep/main/install.ps1 | iex`. I read the first script. I did not run either.
- It puts the program in `~/.opengrep/cli/<version>/`, with a link from `~/.opengrep/cli/latest`. It makes a link in `~/.local/bin` only if that folder exists. Thus the check must look on `PATH` and in `~/.opengrep/cli/latest`.
- **For a test in a cloud session:** download `opengrep_linux_x86` from `https://github.com/opengrep/opengrep/releases/download/v2.2.0/` to a temporary folder. In 2.x the names `manylinux` and `musllinux` do not exist. SHA-256 of the file that I used: `c5c4eaa125fb86348107e90faedee4fb8dfcd69b02eede3d035a7dd798e73a74`. This is my measurement, not a published value.
- The `.sig` and `.cert` files are next to it. I examined the signature and the certificate chain with `openssl`: the release workflow of `opengrep/opengrep` built it from commit `9978e7fc`, the tag `v2.2.0` **[T]**. The transparency log was not examined **[N]**.
- **Result for the user:** each new cloud session shows the guidance until the setup in `Claude-Cloud` installs Opengrep. That is separate work.

## Item 5: how to give the shell rules

**Trigger:** a read, a write, or an edit of a script file, the same as for the other languages. No shell tool call is a trigger. The hook, its wiring, and the one-time record do this now, so the shell rules need no new hook.

**How the hook finds the shell of a file:** `languageOf` in `rule-files.mjs` does this now.

1. The extension, from `languages.json`.
2. If the name has no extension: the first line, such as `#!/usr/bin/env bash`. The hook reads the file for this.

The extension comes first. Thus a `.sh` file with `#!/bin/sh` or `#!/usr/bin/env zsh` gets the Bash rules. For `sh`, the text of the rules gives the POSIX form.

**Limit:** if the agent makes the script with a heredoc in a shell command, no file tool runs, so the hook sees nothing. The rules come at the next read or edit of a script. Build nothing for this.

**Files that change**

| File | Change |
|---|---|
| `skills/principle-code-quality/guidelines/` | The new rules, in the form that orchestrator A defines |
| `hooks/code-quality/languages.json` | `shell` becomes `bash`, and `.zsh` and `.zsh-theme` go to `zsh`. Add `fish` (`.fish`) and `xonsh` (`.xsh`) only if the user selects their rules. No rule uses `shell` now |
| `hooks/code-quality/rule-files.mjs` | `SHEBANG_LANGUAGES` has only `python` and `node`. Add `sh`, `bash`, and `dash` as `bash`, and `pwsh` as `powershell`. Add `zsh`, `fish`, and `xonsh` if the user selects their rules |
| `hooks/code-quality/runners.mjs`, new `opengrep-rules.yaml` | The runners for ShellCheck, for Opengrep, and for PSScriptAnalyzer if the user selects it. It has `LINTERS_BY_LANGUAGE`, which a test reads |
| `hooks/logic/edit-code-quality.mjs` | Send the findings (item 5a) |
| New `hooks/logic/session-opengrep-check.mjs` | A separate hook ID, so that the user can turn off only this check |
| `hooks/claude-hooks.json`, `codex-hooks.json`, `copilot-hooks.json`, `devin-hooks.json` | Add the session check. No other change. B, D, and E can also change these files |
| `hooks/tests/code-quality-rule-files.test.mjs` | `REQUIRED_KEYS` and `OPTIONAL_KEYS` reject an unknown metadata key |
| `scripts/generate-plugin-manifests.py` | The description of the plugin has the number of skills and says what the hook does |

**In each harness, from the adapters and the wiring**

| | Claude Code | Codex | Copilot CLI | Devin |
|---|---|---|---|---|
| Guidance after a file | Read and edit | Edit only | Read and edit | Read and edit |
| One time for each agent | Yes | Yes | One time for each session: the adapter does not read `agentId` | One time for each session: no agent ID is documented |
| Session start is wired | Yes | Yes | Yes | Yes |

**Traps**

- One message has a limit of 9,000 characters. A rule that does not fit comes with the next read or edit of that language.
- The hook stops after 8 seconds, and all linters together have 5 seconds.
- If Opengrep is missing, fails, or is too slow: no hit, and the write continues. The present test "a missing linter gives the guidelines and no error" shows the form.
- Start Opengrep with an argument list and no shell. Never run the text of a command.
- Hook tests before the work: 178 pass, 0 fail.

## Item 6: reference files

- Place: `skills/principle-code-quality/references/`. The rule text gives the full path, so that the agent can read the file in each harness.
- The recommendation is two files, Bash and PowerShell, with only the work that occurs in a script. See the other file.
- **Shells for the tests [T]**, all outside the repository: `MISE_DATA_DIR=<temporary folder> mise install shellcheck powershell conda:zsh conda:fish`, and `uv pip install --target <temporary folder> xonsh`. PowerShell needed `DOTNET_SYSTEM_GLOBALIZATION_INVARIANT=1`.
- Mark the examples for Bash 3.2 and PowerShell 5.1 as "not tested". They cannot run here.

## Item 8: the official Opengrep skill

- Source: `skills/opengrep/SKILL.md` in `opengrep/skills` at `bfbc241`, MIT, "Copyright (c) 2026 opengrep".
- Put it in `skills/opengrep/`, with the text not changed. Change only the metadata: license, version, author, homepage, source. Add `LICENSE-opengrep` and a line in `NOTICE.md`, then run the generator.
- Lint now **[T]**: 0 FAIL, 1 WARN (538 lines, limit 500). Keep the WARN, because the text must stay the same.
- The skill does not name Bash, and its rulesets such as `p/python` come from the internet.

## Do not build

- A pattern for each rule. Many rules need judgment.
- Runs of Ruff or ESLint for the `warn` rules, or a hook that installs a tool.
- Opengrep rules for Bash. ShellCheck replaces them.
- Rules about logs in scripts: item 4 replaced them.
- Guidance or a block for commands in the shell tool.
- Changes to the guard.
