# Build notes for the shell standards

The user accepted `shell-standards.md`. Build only from that file. All other shell files in this folder are background.

## 1. The rules

One file for each rule in `skills/principle-code-quality/guidelines/`, in the form of the present files. The file name is the ID with `-`: `bash-script-order.md`. `severity: warn`, `enabled: true`, empty `detectors:`, and the languages `bash`, `zsh`, `powershell`, `fish`, or `xonsh`.

Do not change an existing rule file. No linter, no new hook.

## 2. The files that trigger the rules

The user: "we might need to update what files trigger the standard guidelines, um, and like we might need to add uh, support for PowerShell, script, fish, conch files, and so on." ("conch" is xonsh.)

**The hook,** for all harnesses:

| Language | `hooks/code-quality/languages.json` | First line, in `SHEBANG_LANGUAGES` of `rule-files.mjs` |
|---|---|---|
| `bash` | Rename the present `shell` to `bash`. Remove `.zsh` and `.zsh-theme`. Add `.bashrc`, `.bash_profile`, `.bash_aliases`, `.profile` | `sh`, `bash`, `dash`, `ksh` |
| `zsh` | New: `.zsh`, `.zsh-theme`, `.zshrc`, `.zshenv`, `.zprofile` | `zsh` |
| `powershell` | Present now: `.ps1`, `.psd1`, `.psm1` | `pwsh`, `powershell` |
| `fish` | New: `.fish` | `fish` |
| `xonsh` | New: `.xsh`, `.xonshrc` | `xonsh` |

No present rule uses the language `shell`, so the rename changes nothing for others. The first line is read only if the name has no extension at all. A file such as `deploy.foo` gets no rules, also with a `#!` line.

Keep `.tmux`: tmux plugins use it for Bash scripts. The usual configuration name, `.tmux.conf`, does not match.

The user has not approved this list yet.

**The skill,** so that Claude Code also loads the general rules for these files: `paths` in `skills/principle-code-quality/SKILL.md` has only `**/*.sh` and `**/*.ps1`. Add `**/*.bash`, `**/*.zsh`, `**/*.fish`, `**/*.xsh`, `**/*.psm1`, `**/*.psd1`. Change no other line there.

## 3. Test

Add to the present hook tests: one file of each shell, and one file with only a `#!` line, get the rules of their shell one time. Run `node --test plugins/nikki-stack/hooks/tests/*.test.mjs`, then the generator.

## 4. Open: two examples to correct

`bash.script.own-folder` and `fish.script.own-folder` use `cd`. A test showed that a relative path from the user, such as `input.txt`, then fails. These replacements passed the same test in Bash and fish 4.10. The user must approve them before `shell-standards.md` changes:

- Bash: `script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"`
- fish: `set script_dir (path resolve (status dirname))`
