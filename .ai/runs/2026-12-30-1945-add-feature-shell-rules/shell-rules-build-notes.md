# Build notes for the shell guidelines

This file is for the agent that builds items 5 and 6. Nothing is built. The facts are from the branch `claude/guard-guidance` at `7e0cde5c`, and from tests on 2026-12-30. **[T]** = tested here.

The 32 guidelines are in `shell-guideline-inventory.md`. Their sources are in `shell-guidance-recommendations.md`.

## Decisions of the user

- The rules are for script files that an agent creates or changes, not for commands in the shell tool.
- They are guidance. Nothing blocks.
- No linter: "I think what we can do is just detect the file names. And or the file types that are being worked on, and then issue guidance like we're doing for the rest of them."
- The 16 rules for Bash, sh, and PowerShell, two reference files, and no Opengrep: "That is fine. With no open grep."
- Later, also the 8 rules for zsh, fish, and xonsh: "okay. Let's support those."
- **No reference files:** "the reference files themselves need to be broken into individual guidelines. [...] the guidelines are what are given on certain file types". So item 6 is now part 2 of the inventory, with 8 guidelines. The user accepted them. The user also thinks that there are too few guidelines, so more can come after the user selects references from `shell-references.md`.

**Dropped with Opengrep:** its checks for the other languages (item 5a), the check at session start, and its official skill (item 8). The research on Opengrep and the other linters is in the commits `8da946a3` and `7a1ca299` of this branch.

## Item 5: the shell rules

**Trigger:** a read, a write, or an edit of a script file, the same as for the other languages. No shell tool call is a trigger. The hook, its wiring, and the one-time record do this now, so the shell rules need no new hook.

**How the hook finds the shell of a file:** `languageOf` in `rule-files.mjs` does this now.

1. The extension, from `languages.json`.
2. If the name has no extension: the first line, such as `#!/usr/bin/env bash`. The hook reads the file for this.

The extension comes first. Thus a `.sh` file with `#!/bin/sh` or `#!/usr/bin/env zsh` gets the Bash rules. For `sh`, the text of the rules gives the POSIX form.

**Limit:** if the agent makes the script with a heredoc in a shell command, no file tool runs, so the hook sees nothing. The rules come at the next read or edit of a script. Build nothing for this.

**Files that change**

| File | Change |
|---|---|
| `skills/principle-code-quality/guidelines/` | 32 new rules, in the form that orchestrator A defines. Leave `detectors:` empty. `shell.error.hidden` has the languages `bash, powershell, zsh, fish, xonsh`. Its example is for Bash, so check that the text is clear for the others. Part 2 of the inventory names the languages of each guideline |
| `hooks/code-quality/languages.json` | `shell` becomes `bash`. Move `.zsh` and `.zsh-theme` to `zsh`. Add `fish` (`.fish`) and `xonsh` (`.xsh`). No rule uses `shell` now |
| `hooks/code-quality/rule-files.mjs` | `SHEBANG_LANGUAGES` has only `python` and `node`. Add `sh`, `bash`, and `dash` as `bash`, `pwsh` as `powershell`, and `zsh`, `fish`, and `xonsh` as their own |
| `hooks/tests/` | A test that a file of each shell, and a file with only a `#!` line get their rules one time |

No new hook, no runner, and no change to the wiring of the harnesses.

**In each harness, from the adapters and the wiring**

| | Claude Code | Codex | Copilot CLI | Devin |
|---|---|---|---|---|
| Guidance after a file | Read and edit | Edit only | Read and edit | Read and edit |
| One time for each agent | Yes | Yes | One time for each session: the adapter does not read `agentId` | One time for each session: no agent ID is documented |

**Traps**

- One message has a limit of 9,000 characters. A rule that does not fit comes with the next read or edit of that language.
- Hook tests before the work: 178 pass, 0 fail.

## Tests of the examples

- **Shells for the tests [T]**, all outside the repository: `MISE_DATA_DIR=<temporary folder> mise install powershell conda:zsh conda:fish`, and `uv pip install --target <temporary folder> xonsh`. PowerShell needed `DOTNET_SYSTEM_GLOBALIZATION_INVARIANT=1`.
- Mark the examples for Bash 3.2 and PowerShell 5.1 as "not tested". They cannot run here.

## Do not build

- Reference files.
- A linter, a custom check, or Opengrep.
- Guidance or a block for commands in the shell tool.
- Changes to the guard.
