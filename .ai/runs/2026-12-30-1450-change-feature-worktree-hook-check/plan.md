# Plan: guard, guidance, and shell rules for nikki-stack

- **Branch:** `claude/peaceful-mayer-1sc2p3`
- **Scope:** `plugins/nikki-stack` only
- **Each item:** tests first, a review by a different agent, its own commit
- **Do not merge** before item 1 is complete

| # | Item | Status |
|---|---|---|
| 1 | Correct the guard | Corrections written, 400 hook tests pass. Review not done |
| 2 | Separate the hooks | Not started |
| 3 | An own folder for each agent | Not started |
| 4 | Guidance files with metadata | Not started |
| 5 | Shell rules and Opengrep | Not started |
| 6 | Reference files | Not started |
| 7 | Logs | Not started |
| 8 | A skill for guidance injection | Not started |
| 9 | Code changes occur in a worktree | Not started |

## 1. Correct the guard

Goal: an agent does not delete files outside its worktree by accident. The text from the agent is untrusted input.

- Follow variables only in simple lines that the hook fully understands. All other forms give the agent guidance.
- If the check fails or takes too long, ask the user. Do not let the command pass.
- Make sure that the worktree is real. Show special characters clearly in the question.

Done when: all 8 review findings are corrected, and a second review finds no accidental delete outside the worktree that passes.

Limit: the guard cannot see what a script deletes.

## 2. Separate the hooks

| Group | Rule | Hooks |
|---|---|---|
| Guard | Stops a dangerous action, in each session | Destructive commands, skipped Git hooks, weaker lint settings |
| Pipeline | Needs a run and the role of the agent | Each agent writes only in its own folder |
| Code quality | How to write code and commands | Code rules, shell rules |
| General | Helps in each session | User rule files, loop and wide-change warnings, context size, Markdown guidance |

Done when: each hook is in its group, the hook IDs are the same, and all tests pass with the same behavior.

## 3. An own folder for each agent

- Each agent writes only in its folder in `.ai/runs/<run>/`, such as `05-reviewer/`.
- The programmer and the skill writer can also change product files.
- The read-only roles, such as the reviewer, get the Write tool for their folder.

Done when: a write outside the folder is blocked, and the message names the correct folder.

Limits: this checks the file tools, not Bash commands. The user accepts a small chance that an agent writes outside its folder. Devin does not document a role name for the hook.

## 4. Guidance files with metadata

- Each guidance text is a file with metadata, such as `id`, `versions`, and `enabled`. The structure is the same as for the code-quality rules.
- The guard guidance has its own folder.
- The hook shows the user a notice with the guidance IDs. In Devin, the agent writes the line. A subagent puts the line in its report.

Done when: a rule can be turned off in its file, and the user sees the notice in Claude Code.

## 5. Shell rules and Opengrep

- Shells: Bash and sh (3.2, and 5.1 or later), PowerShell (5.1 and 7), fish (3.6 or later), zsh, xonsh.
- Content: code smells, and commands that are easy to read and approve.
- An agent gets only the rules for the shell that it uses, one time.
- Block only a long program inside a command. The guidance then says to put it in a file.
- Opengrep is required. A check at session start gives the install command if it is missing. The agent asks the user before it installs. The hook installs nothing.

Done when: each shell has its rules, and a session without Opengrep gives the guidance.

Limit: Opengrep does not list PowerShell, fish, zsh, or xonsh. Its Bash support is not tested yet.

## 6. Reference files

- One file for each shell: "for this type of work, write it like this."
- Tasks: find files, repeat a step for many files, change text, use JSON, run checks, handle errors, download a file, use a temporary folder, run a longer program.

Done when: each example that can run here is tested, and the others are marked.

## 7. Logs

- A script that an agent writes logs its steps, its changes and deletes, and its errors.
- When an agent runs a script, it saves the output and the errors in a log, and says where the log is.
- No passwords, tokens, or keys in a log. The log does not hide a failure.

Done when: the rules and one tested example for each shell exist.

## 8. A skill for guidance injection

- A template, good and bad examples, the delivery methods, and the differences between the harnesses.
- It is in `nikki-stack` only.

Done when: a new guidance file that follows the skill works with no change of the code.

## 9. Code changes occur in a worktree

- An agent that changes files in a Git repository works in a worktree. The rule depends on the work, not on the role. Other agents need no worktree.
- The orchestrator makes the worktree with `git worktree add`, and gives its path to the agent. This is the same in all harnesses.
- Each agent, also the programmer, writes directly to its own folder in the run directory.
- The guard must also accept a command that names the worktree, such as `cd <worktree> && rm -rf dist`, because the session of the agent starts in the main checkout.

Tested in Claude Code: an agent with such a worktree wrote its code in the worktree and its report in the run directory, both with the Write tool. The automatic worktrees of Claude Code block that report, so the plan does not use them.

Done when: a programmer changes code in a worktree, writes its report to its run folder, and can delete files in the worktree with no question.

## At the end

- A live test in Claude Code. Support for the other harnesses comes from documentation and automatic tests, unless they can run here.
- A pull request to `develop` only if the user asks for it.
