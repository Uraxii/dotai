Finding 1 (glob through a symlink that leaves the worktree): the user asked to resolve the full path before the decision. Fix it.
Unclear rm in a worktree: the user wants one system that works in all harnesses, with no start hook. The hook blocks (deny) and gives the agent guidance to run rm as a separate command with the full path. Same pattern as edit-markdown-guidance.
Change by the user: the guidance tells the agent to write a full path that the hook can identify, not to run a separate command.
Readable commands: the user accepted the six rules in the code-quality system, with a block only for a long program inside a command. Added by the user: support Bash and PowerShell, with the rules that depend on the common versions ("if Bash version this, if PowerShell version this").
User, for the next part:
- Research the code smells of each shell language, for scripts and for the command line. Also support other shells, such as fish.
- Variables in rm commands are allowed. The guard must follow what they will do, with no extra output tokens for the agent.
- Clear separation between the guard and the code-quality skill.
- Perhaps tools that the hooks reuse to validate without an agent.
Design for both parts shown to the user. The user's reply: "For code quality, also include the conch shell." Read as xonsh. No other change, so the work starts: guard first, then shell rules.
xonsh confirmed: its site says that the name sounds like "consh". Add it with the .xsh file type.
User: "For common problems, can we provide reference files that the agent can use saying like, hey, when you're running this type of work, you should write it like this." Goes into the code-quality part: one reference file for each shell, with an example for each type of work. The rules that the hook sends give the path of the file.
User: guidance is structured like the code-quality guidance, with metadata in YAML at the top of each file. The agent announces when it is given guidance.
- Applies to the shell rules, the reference examples, and the guard guidance. The guard keeps its own directory, so the two parts stay separate.
- Announcement: one line with the guidance IDs, from an instruction in the hook text, so it works in all harnesses. A subagent puts it in its report.
Announcement, decided by the user: the hook shows the guidance IDs directly to the user where the harness can do it (Claude Code and Codex: systemMessage, Copilot: progress status line). Only in Devin does the agent write the line.
User: guidance injection will be in several plugins. Make a skill in dotai with reference files, a template, and good and bad examples, that explains how to do this correctly. Reuse the files that we can, and keep the structure of guidance the same, or as similar as possible, in each plugin.
User: "This is fine, but we're only focused on Nikki Stack right now. Do not touch the other plugins." So the write-guidance skill goes in nikki-stack, not in the skills plugin, and the generator copies no shared code to other plugins now.
User asked if Opengrep is worth a dependency, and said not to worry about its speed. Plan: an optional detector for the code-quality rules in nikki-stack, like ruff and eslint. If it is missing, the rules still work as guidance. The hook never installs it. The guard does not use it.
User: "Don't forget that when we're checking the path from the agent, that it should be considered untrusted input." So a check that is slow or fails must not let the command pass, the hook never runs the text, and messages must show the text safely.
User: "Agents should be instructed to write logs when they run scripts." A code-quality rule for all shells, with an example in each reference file.
- Applies to script files, not to short commands.
- The log keeps the output and the errors, and the exit code of the script stays correct.
- No passwords, tokens, or keys in the log. The log is not committed.
User, more on logs: "Or when they make their own scripts, it should include logs." So a script that an agent writes also logs its own steps.
User: subagents can write only to their own pipeline directory. For example, a reviewer can write files, but only in the directory that it is given.
Tested in Claude Code:
- The hook gets agent_type and the full path of each Write.
- An isolated subagent cannot use Write on the main checkout. It can write in its own worktree.
- Files in .ai/ do not keep the worktree: it is removed when the subagent stops. At SubagentStop the files still exist, so a hook can copy them.
Design: a separate guard hook. Roles that change no product code write only in .ai/runs/<run>/<number>-<role>/ of their worktree. At the end, a hook copies that directory to the main checkout.
Review of the guard: BLOCK. All 8 findings are accepted. Direction: follow variables only in simple lines that the hook fully understands (allowlist); every other form is unclear. A check that crashes or takes too long asks.
User: the run directories are local files and "should really never be in the repo". Sometimes they can be committed to a throwaway place for a handoff, but "they should be local mostly".
Tested: an isolated subagent can use Write on a directory outside the repository, also with normal permissions if the folder is added with --add-dir. A link from .ai in the checkout to that directory is blocked.
So: the run directory is outside the repository, and no hook copies reports. This replaces the copy at SubagentStop.
User, on the run directories: "that's how that should work already with the orchestrator and the runs with pipeline." So keep the run record of the pipeline as it is. Change only its base folder, to ~/.nikki-stack/runs/<project>/, and add what is missing: the Write tool for the read-only roles, and the hook that enforces the directory.
User, replaces the ~/.nikki-stack decision: the run directory is in .ai/ by default, and "the user can override this with instructions". .ai/ is ignored by Git most of the time, so it is fine to put files there.
So .ai/runs/ stays. A subagent in its own worktree writes to the same path in its worktree, and a hook at SubagentStop copies its directory to .ai/runs/ in the main checkout (tested: the files still exist at that moment).
User: "I really just want the each agent to have their own folder in the run directory. And that's kind of the main change I'm asking for. But you're talking about having these extra instructions that I'm not asking you to build."
So the scope is only: each agent has its own folder in the run directory and writes only there. Removed: the copy hook, a new location, and any override feature. Do not add parts that the user did not ask for.
Hook groups, confirmed by the user for the general group ("yes, keep those four in the general group"):
- guard: destructive commands, skipped Git hooks, weaker lint settings
- pipeline: each agent writes only in its own folder
- code-quality: code rules and shell rules
- general: user rule files, loop and wide-change warnings, context size, Markdown guidance
The hook IDs do not change. The user did not ask for a guard skill, so there is none.
User: "yes, add Opengrep as optional, and keep the order". The order below is confirmed.
User, replaces "optional": "Open grep should not be considered optional. A start session hook or something should check. If it is installed, and if it is not installed, it should issue guidance on how to get it".
- The code-quality group checks for Opengrep at session start. The session-start event is already wired for edit:code-quality in Claude Code and Codex; check Copilot and Devin.
- If it is missing: guidance with the install command for the operating system. The hook does not install it.
User: "There should be a plan file that you are giving me instead of writing it out." The plan is in plan.md. Keep it up to date and send it, with no copy in chat.
User, corrects item 9: "when a like programmer or some agent needs to make a code change or change to a Git directory, it should be working in a work tree. But not every agent requires its own work tree."
User, item 9: "The problem with step 9 is that agents should be able to write directly to the directory in their run." So no report goes through the orchestrator, and the plan does not use the automatic worktrees of Claude Code.
User: "If there is a small chance that an agent can come up with some way to write outside the directory, but it is unlikely, we can accept that." Add no more checks for it.
User: "yes, step 9 is correct now". The plan in plan.md is confirmed.
Handoff: the programmer of the corrections was stopped before its report. Its code is complete enough to pass all hook tests. A fresh review must still approve it.
