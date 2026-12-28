# Hardening to do later

The user wants a simple, reasonable version first. These findings are known and not corrected. Source: `02-skeleton-review-3.md`.

1. Codex runs the command when a deny reason contains half of an emoji. Correction: `.toWellFormed()` on the text before `JSON.stringify` in `hooks/run-hook.mjs`.
2. In Claude Code, the notice of a broken guard goes only to the debug log. Correction: also write it as `systemMessage`.
3. Codex and Copilot lose the deny if an open child process inherits the stdout or stderr of the hook.
4. `pipeline(…, process.stdout)`, `stdout.end()`, and `stdout.cork()` in hook logic lose the deny with no notice.
5. The hook lint accepts `; exit 0` when `run-hook.mjs` is only in a comment.

Not tested: Devin, Windows.

From `03-guard-hooks-review.md`:

6. `any:user-rules` reads rule files that git tracks, so a cloned repository can supply rules. The ECC check is about 55 lines. A short form is 5 to 10 lines.
7. Each shell command starts 3 pre-tool hooks and 1 post-tool hook, about 90 to 177 ms. One dispatcher for each event is 20 to 40 lines in `run-hook.mjs`.
8. `bash:destructive-command` denies `git commit --amend` and `git rm -r --cached <dir>`. This is the ECC behavior (decision 89).
9. `edit:code-quality` was not built in step 3. It is built now: `07-code-quality-hook.md`.

From `04-agents-skills-review.md`:

10. `principle-finding-needs-a-case` and `reviewer.md` define a blocking finding in different words.
11. The plugin has no license for its own code and no icon. The user selects the license.
12. Not tested: the Codex fallback for agents, and if Devin finds `skills/` with no key in its manifest.

From build step 5:

13. `tool:loop-and-scope` counts the files that the orchestrator writes in the run directory. A long run can reach the limit of 20 files with them.
14. `restore` from a `state:` commit writes all of `.ai/` of that commit. If a project tracks other files in `.ai/`, it replaces them with the older versions.

From `05-run-directory-review.md`:

13. `session-run-context.mjs` line 13 says "the first stage that is not done". The specification says `running` or `pending`.
14. The entry skill states that git ignores `.ai/`. A different project may not ignore it.
15. If an earlier save was pushed and a later push fails, `restore` takes the older state branch and not the newer `state:` commit.
16. Not tested: a push of a state branch to a real remote.

From the build of `07-code-quality-hook.md`:

17. With Python older than 3.11, `ruff_runner.py` cannot start. The agent gets `ruff output was not understood`, and only the `ast` rules run.
18. On Windows, npm installs `eslint.cmd`, so the hook says that ESLint is not installed.
19. Each tool problem is shown one time for each agent and session. A later timeout on a different file gives no notice.
20. A patch hunk must match the text on disk exactly. If it does not, and for a file that a patch moves, the hook checks only after the write.
21. A tool has 1.5 seconds. A slow ESLint start gives a notice and no deny.
22. Not ported: the limits of 50 files, 1 MB for each file, and 16 MB of input; the second check of a linked file at its real path; the deletion of state older than 7 days and the private file modes; the environment variables for the rule directory and the data directory; the `check` command; the references generator; the notice that ESLint could not list its config files.
23. Not ported: the recorder tests of `eslint-loaded.cjs`, and most edge cases of Ruff selectors, git ignore rules, and ESLint settings.
24. Codex has no read tool, so the event after a read is not wired there.
25. Not known: the session start sources of Copilot and Devin. If they have no `compact` source, the global rules do not come again after a compaction.
26. Not known: if Copilot delivers prompt context, and if Devin delivers context before a tool call. If a harness drops it, the hook still marks those rules as sent.
27. The neutral event has new fields that `02-skeleton.md` does not show: `agentId`, `source`, `oldText` and `replaceAll` on an edit, `hunks` on a patch update.
28. The four `hooks/*-hooks.json` files are edited by hand. The generator holds only their paths.

From the build of decisions 91 to 97, and its review:

29. `session-run-context.mjs`, when an open run exists, says "If the request is different work, start a new run." It does not name the `pipeline` skill.
30. `resume-work` says to continue "at the first stage that is not done". After a redo, an old `failed` entry comes before the `running` entry in `run.json`.
31. The Copilot cloud agent and the CLI autopilot mode change a confirm to a deny. The reason there does not tell the agent to ask the user.
32. Plan section 4 and plan line 159 are older than decisions 91, 92, and 93: they name `principle-pick-a-workflow` as the only entry, the announcement line, and the old tier rule.
33. `run-record.mjs start` does not write `request.md`. No command adds a stage in the middle of a run.
34. `save-output --agent-id` depends on the Claude Code transcript format. `--redo` marks Commit as `failed` when the user wants a change at Gate 2.
35. Not run with a real model: `--redo`, the tier change in `fix-defect`, and the confirm prompt in a live harness.

From the build of parts 1 to 3 of `09-agent-rebuild.md`:

36. `review-a-change` keeps the ECC words "a summary with zero rows". The reviewer output has a list and the words "No findings", not a table.
37. `principle-code-quality` says that a new hit on a `block` guideline denies the edit. In Devin a hook can fail open.

From the build of part 4 of `09-agent-rebuild.md`:

38. Not run in Devin, Copilot, or Codex: the orchestrator gives the skills directory in the brief. No live test shows that it does so there.
39. In the real run, the two reviewers each reported one LOW finding whose fix was "no code change". By question 1 of "Do not nit-pick" that is not a finding.
40. A few rules that left the agent files are in no skill of that agent's list. The report of part 4 has the table.
41. `state-branch.mjs restore` reads one commit. After a pushed save with handoff h1 and a later save with h2 whose push failed, a new clone restores h2 and the run but not h1. h1 stays on the remote state branch.
42. `state-branch.mjs restore` selects the newest save by author date. A failed save makes two commits in the same second, and a tie can select the local state branch, which has no earlier handoff. Seen with a work branch name that sorts after `nikki-stack-state`. Clocks that differ between machines can also select the wrong save.
43. The run journal `tools.jsonl` keeps credential forms that the redaction does not know (`curl -u`, `mysql -p`, `docker login -p`, and others), and `save` pushes the journal. Finding 4 of the Devin review on pull request 275. The user decides.
44. Items 41 and 42 are corrected in `942307d`, apart from clocks that differ between machines. New limit from that commit: `restore` takes a handoff only from a save commit that changed it. If an ordinary commit edits a tracked handoff and a later save does not change it, a restore writes the older version. The hand-off playbook forbids an edit to an earlier handoff. A handoff that was deleted can also come back.
45. 2026-12-26: `state-branch.mjs`, `tool:run-journal`, `session:run-context`, and `test:deny-marker` are removed (commits `4eb1bbc` to `02b3a69`). Items 14, 15, 41, 42, 43, and 44 no longer apply. The save and restore are two Git command blocks in `principle-pick-a-workflow`. New limits: no second storage place when the push fails; a new session gets the open-run notice only from a sentence in `pipeline`; no hook loads `reply-contract.md`.
46. Devin review on `02b3a69`, Save block in `principle-pick-a-workflow`: a background `git fetch` between `git read-tree FETCH_HEAD` and `git commit-tree -p FETCH_HEAD` can change the parent. The push is then rejected and prints no "Saved" line; nothing is lost and a second try works. Smallest correction: resolve `FETCH_HEAD` to a commit id one time, directly after the fetch, and use the id two times.
47. Devin review on `02b3a69`: the Save and Restore blocks are POSIX shell. A Copilot session in PowerShell cannot run them. The removed `state-branch.mjs` was Node and had no such limit. Options: one sentence that tells the agent to run the block with Git Bash on Windows (not tested), or a Node script again.
48. Devin review on `34409e5`: the handoff template does not name the run directory or the running stage. If the checkout has `.ai/runs/active` for a different run, `run-record.mjs` writes to that run after a pickup. Possible correction: one line in the handoff for the run name, and the pickup sets `.ai/runs/active` to it.
49. Devin review on `3bb9c51` (optional): the "Keep" step of `workflow-prototype` commits the prototype to a throwaway branch but does not say to push it. The text is a copy of the mpocock source, which also has no push. Possible correction: the words "and push it".

50. `scripts/generate-plugin-manifests.py:640-647` (commit `8b5a8a8`): the Claude manifest lists every file in `agents/claude/`, so `--check` no longer fails when a role is removed from `agent-roles/` and its generated file stays. Correction: name `zakia.md` in the `PLUGINS` entry and list the role files plus that name.
51. `agents/claude/zakia.md:13` says that code edits "always go to a delegate"; `skills/pipeline/SKILL.md` says to make a one-line change yourself. Worst case: a one-line change goes to a delegate.
