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
Second review of the guard: BLOCK, one blocking finding (the order of a delete and an `ln` or `mv`). Accepted. `rm -rf .GIT` gets the same decision as `.git`.
User: "yes, add the find deletes to item 1". The guard checks `find -delete` and `find -exec rm` too.
Third review of the guard: BLOCK, one blocking finding (`find $(...) -delete` passes). Accepted, together with the word order of `-prune`.
User: no full CI for now. Run only the related tests locally, and do not rely on the CI in GitHub, because it is slow.
Item 3 live test passed, review approved, pushed as `f22b267`.
User, on a sandbox for each subagent: "I think we're over engineering this." No sandbox, no prototype. Instead: "figuring out how to make the guarded commands more reliably checkable might actually be the correct approach".
Proposed to the user, NOT yet decided: the guard accepts a delete only in a simple form with the paths written out, and blocks other forms with guidance. This would replace "Variables in rm commands are allowed" and come before item 4. The design of item 4 is also NOT yet approved.
User: "have a researcher check online and see if anyone else has solved this problem yet." The research on delete guards for agents runs. No change to the guard until the user decides.
User: "Disregard the idea that we're going to be changing the guard hooks." The guard stays as it is. New direction: "We should be instructing agents better on how to avoid [...] using risky commands. If there's another way to do their work, they should be doing that."
User, on the guard: "keep the exact same rules that we had originally. And instead we build something like code quality that gives instructions to the agent on how to better do [...] the command in a safer way. And if the agent still needs to do it, then we can prompt the user."
User, corrects the place: "we should be changing the guard [...] that blocks things with a hook, and we should add guidance files instead. [...] these guards are not something that go in code quality because it's not in the scope of that skill." So: no separate hook in code-quality. The guard hook gives the guidance from its own files (item 4). Item 8 is the skill that explains how to offer guidance with a hook.
This replaces the earlier "Disregard the idea that we're going to be changing the guard hooks".
User: "get rid of one. We're going to reset back to the original state. Of that hook. Or of these hooks. That we had before we started this work. Then go ahead and recreate this plan." So: remove the changes of item 1. The original state is `c3f36f1`. Items 2 (groups) and 3 (agent folder) are not part of item 1.
User, on logs: "when guidance is given to an agent from a skill, that should be logged. [...] ECC has its own logging system that we brought in. We can keep that. But additionally, I would like to be able to know when agents are given guidance. And what guidance they got." This replaces item 7 (logs for scripts).
User, on item 2: "we shouldn't have changed anything. We were just defining the scope of when we're adding a new hook. Or a new rule, where it goes." So the move of files in `7ceb865` is undone too. The groups are only a definition.
User, on the old tool log and the defect in the original guard: "I don't really care about the old problems. That's fine. Let's just keep the hook how it was for now." So: no tool log, and no correction of the defect.
User: "We should be reverting back to what is on main, and then recreate the plan", then: "Go from develop and then make a feature branch off of develop." New branch: `claude/guard-guidance`, from `develop` (`7e0cde5`), which has the same content as `main`. The old branch `claude/peaceful-mayer-1sc2p3` stays on GitHub, unchanged, at `f22b267`. None of its work is in the new branch.
User, on the order: "we should start with [...] updating the skill quality or whatever thing we're using now to have agents create skills. We should include skill hook guidance in that. That should probably be the first track before we do any other guidance work." So: no new skill. `principle-write-a-skill` in nikki-stack gets the guidance about hooks, and this is item 1.
User: "OpenGrep also contains a skill. We should add the OpenGrep skill to Nikki stack." Source: `opengrep/skills` at `bfbc241`, `skills/opengrep/SKILL.md`, MIT. New item 8, in step 1.
User, on the logs: "I'd also like to bring back the ECC logging, and we should investigate if we can add guidance to the ECC logging instead of building our own from scratch." This replaces "no tool log". Result of the check: yes, one log. `tool:run-journal` comes back, and the hook runner adds the guidance lines to the same file.
User: "We're just creating a plan to stage the work. Each of these are likely going to need their own sub-orchestrators. So you will orchestrate this work, but they're going to go to their own orchestrators to handle the actual work, because many of these will need their own research phases, their own planning phases". Check: a subagent of this session has no Agent tool, so it cannot be an orchestrator. A separate cloud session can.
User, on starting stage 1: "Yes, create the branch. [...] next session will kick off work." The branch `claude/guard-guidance` is pushed. The next session starts the orchestrators.
User, on plan A: "I accept its recommended or its recommendations for the questions that it gives. But we would also like to have the like node harness adapter um, explained in the skill as well, so we don't have to have like a bunch of different hooks for each harness. [...] you can build a harness adapter um, instead and give it like a template for it [...] That's preferable. And also, it should be told to use Node for hooks." Sent to A.
User, on plan C: "I was talking that open grep should be used with like hooks in general, to help issue guidance. So this would be more work in code quality." So Opengrep is a general checker for the code-quality hooks, not only for shells. Sent to C. This makes item 5 larger.
User, on the shell work of C: "the shell work, is really like that's more um, research on like shell script smells and how we can add them into code quality as guidance." So the core is research on shell smells, and the result is guidance in code quality. Sent to C.
User, on Opengrep and blocks: "we're not blocking on code smells. We're issuing guidance where we need it. [...] Open grep is like that's the mechanism we're using to detect, and it should be that when Open grep finds or detects one of our rules, it can then issue guidance for it. [...] maybe we should link the um, the open grep like rule ID or something to the guidance that it gives, so we can easily link between those. Or maybe we have the detection rule as metadata in the guidance file." So code smells give guidance only. The form of the link is open. Recommended to the user: the `detectors` line names the Opengrep rule ID. Sent to C.
User, on the scope of C: "the sub orchestrator C is kind of just doing the research on script smells. And basically building out the recommended guidance, or like giving recommendations on [...] what guidance we should build. For the shell scripts. And then we'll probably need another sub agent to implement it and do all the additional work. On the code quality skill". So C does research only. A new orchestrator F (code quality) builds items 8, 5, and 6 in stage 2. F is not started.
User, on the shell work: "I'm not talking about when it's like building shell commands to run things. I'm specifically talking about when it's creating script files." So the shell guidance is only for script files. The point about a long program inside a command is removed. Sent to C.
Reported by B, decided by the user in the session of B: no hook for the agent folders, the brief names the folder and the worktree, and the run directory is `.ai/pipelines/`. The design is not approved yet. Effect: E adds the agent ID and role to the adapters, and reads `.ai/pipelines/active`.
User, in the session of C, reported by C, on ShellCheck for Bash and Opengrep for other languages: "That's perfectly fine. Um, we can keep open grep as an option. But that's fine if we don't have a good way to use it. We can just drop it for these checks. And yes, script analyzer, like, is there just no good linter for PowerShell? That seems strange." So ShellCheck checks Bash and sh. Open: is Opengrep still required?
