---
title: "Remove the code comments from nikki-stack 0.5.0 before the release"
created_unix: "1798776934"
repository: "https://github.com/Uraxii/dotai"
branch: "claude/handoff-code-comments"
commit: "c3df481"
previous: ".ai/.handoffs/handoff_1798731615_nikki_stack_harness_feedback.md"
next_session_name: "Remove code comments from nikki-stack 0.5.0"
---

> This handoff is a record from an earlier session. If you received it, do not edit it. To continue the chain, write a new handoff and set `previous` to this file.

## Objective

The long-term goal of the user: "Really, I just want to make it to where it's unlikely that an agent will accidentally delete files that I need."

The present work: agents get and follow the code quality rules of `nikki-stack`, with each tool, also with the shell. Then release it to `main`.

## Next-session focus

The user, on the code of 0.5.0: "WHY ARE THERE COMMENTS????? that was literally a code smell!!!!!"

Then, after the first version of this handoff: "NO COMMENTS PERIOD! pstack did not allow comments. Why are they getting through now? next session investigates."

The next session has two tasks: **find why comments get through** and **remove all of them**.

The change that delivers the code quality rules breaks one of them. `skills/principle-code-quality/SKILL.md`, section "Comments", says: "Default is delete", and "Unsure which clause applies -> delete".

### Investigate: why do comments get through now?

Strong lead, from a text search only. It is not proved yet:

- `pstack` has a separate step that removes comments. `plugins/pstack/skills/no-comments/SKILL.md` starts the agent `comment-sicko` (`plugins/pstack/skills/poteto-mode/references/agents/comment-sicko.md`), which did not write the code. `plugins/pstack/skills/poteto-mode/SKILL.md:41` and the playbooks `opening-a-pr.md:9` and `multi-phase-plan.md:62` run it before each review, and `/deslop` before each commit.
- The same search in `plugins/nikki-stack` finds no such step, skill, or agent. Only the text on comments in `principle-code-quality/SKILL.md` came with the port.
- The comparison with `pstack` in this run looked only at the skill `principle-code-quality`, its rule files, and its hook. So it missed `no-comments` and `deslop`.

Find out: if the step was left out of the port on purpose or by mistake (`plugins/nikki-stack/NOTICE.md`, the Git log, older handoffs), what else `no-comments` and `deslop` did that is now missing, and why the text alone does not stop an agent. Then propose a correction to the user, and build nothing before the user approves. Options to compare: a comment step in the pipeline after each Build, done by a fresh agent, and a hook check for JavaScript, TypeScript, Python, C#, and shell.

**Already known:**

- The change added 168 comment lines: 141 in product code and 27 in tests. `hooks/logic/edit-code-quality.mjs` alone has 31 of them, and had 7 comment lines in total before.
- Each `programmer` listed `principle-code-quality` as read, and still wrote comments.
- No brief of the main session named the rule. The main session saw comments in the diffs and did not object.
- No automatic check exists for it. The hook finds comments only in GDScript function bodies. No rule file in `guidelines/` has the general rule "default is delete": it is only in SKILL.md, so the hook never sends it.
- The verifiers checked behavior, not code style. The reviews were skipped.

**Do this first:**

1. Read pull request 293 (release, `develop` into `main`). It was open and not merged at 2027-01-01 04:15 UTC. Recommend to the user not to merge it before the correction. If it is merged, the correction becomes 0.5.1.
2. Make a new branch from `origin/develop`. Remove the lines of `.ai/runs/2026-12-31-2337-fix-defect-shell-code-quality/comments-to-remove.txt` (file, line, text; the line numbers are of `develop` at `0c0fe10`). Also remove the comments after code on the same line. At least four exist: two in `gdscript-comments.mjs`, two in `shell-written-files.test.mjs`.
3. The user decided: no comments, period. Delete each one, do not shorten it. This is stricter than the list in SKILL.md: doc comments, `shortcut:` lines, and facts about Git, ESLint, or Devin go too. Keep only lines that are not comments for a reader: `#!` lines, license headers that a license requires, and lines that a tool reads. Show the user each line that stays. Where the code is then not clear, rename or extract.
4. Move no reason into a commit message or a new document only to keep it. A reason that protects behavior must have a test. Check that the security reasons (no program of the project after a shell command, no Git filter) have one: `shell-project-programs.test.mjs` and `shell-written-files.test.mjs`.
5. Correct the failed GitHub job `checks`, see "Open items". Without it, the release stays red.
6. Run the checks below, show the result, and ask before the commit and the push.

**Checks:** `scripts/run-hook-tests.sh`, `scripts/lint-hook-references.sh`, `python3 scripts/generate-plugin-manifests.py --check`, and the Node tests of the hooks and of the hook starter (command in the SKILL.md of `principle-write-a-skill`). Before this work: 410 and 102 pass, 0 fail.

**Ask the user:**

- The list in SKILL.md permits some comments. Must the rule change to "no comments"? This is a rule text, so the user decides.
- How far does the removal go? Recommended: all code of `plugins/nikki-stack`, also older comments, except `hooks/secretlint/`, which is code of others. `comments-to-remove.txt` has only the lines that this change added.
- Add the general rule as a rule file, and a check that reports new comments in JavaScript, TypeScript, and Python as advice? Recommended: yes, because the text in SKILL.md did not work. Do not build it without an answer.

## Workstream status

- Done:
  - Devin hooks load from the root `hooks.json`, and find Node outside `PATH` (#290).
  - Code quality rules with each tool, 40 checked rules, no program of the project after a shell command.
  - Hook guide and starter of `principle-write-a-skill` corrected.
  - Comparison with the `pstack` code quality skill.
  - Pull request 292 merged into `develop` by the user.
- Current: release pull request 293 is open. The three start tests passed. The job `checks` failed on `develop` (`0c0fe10`) and on `c51331f`. It passed on `develop` before this work (`a1fd492`).
- Remaining:
  - Remove the comments (this handoff), then the release.
  - Second live test in Devin Cloud: `.ai/runs/2026-12-31-1930-fix-defect-devin-hook-path/devin-live-test-2.md`. It names 0.4.1, so update it to the released version first. The user starts it. After it, remove the personal test copy of 0.4.1 in Devin.
  - Pull request 291 (READMEs, a different agent) is open against `develop`, and can need an update after 292.

## Decisions and constraints

- Respond in ASD-STE100. Only the user edits AGENTS.md, CLAUDE.md, or a rules file. Do not save corrections of the user as rules, in memory, or in code comments.
- The user said for this work: "no more reviews", "no more security reviews", and "Lets just get to a stable state and get the update pushed."
- "stop using commands that get caught by the guard hook. blocks work." Agents delete no folders, leave temporary files in `/dev/shm`, use a new folder for each test, and use no Git command that discards changes. Each brief must say this.
- Each brief for code must also say: add no comments.
- Commit, push, and pull requests only when the user asks. The user merges. Release = merge `develop` into `main`.
- The repository is public: no private or machine-specific information.
- The main session writes no code. A delegate does.
- Rules stay as individual files, and the hook puts their text directly into the context. No location check for the rules. Broken rules are advice.
- Accepted for now: no rules for `cat "my dir"/*`, a loop over a folder in a variable, and `cp -r` in a folder without Git.

All decisions: `.ai/runs/2026-12-31-2337-fix-defect-shell-code-quality/decisions.md`.

## Open items

- **The GitHub job `checks` fails: 394 tests pass, 3 fail, 13 are skipped.** The test "an edit of a part of a line gives that line, and not a committed line with the same text" (`plugins/nikki-stack/hooks/tests/shell-written-files.test.mjs:353`) fails for `claude`, `copilot`, and `devin`. Its last line checks a Python file, which needs Ruff. Ruff is not installed on the GitHub machine, so the result there is an empty list. Other tests that need Ruff are skipped without it. Suggested correction: move the Python part to its own test that is skipped without Ruff, as in the other Ruff tests, and keep the GDScript part for each machine. Then run the tests one time with Ruff not on the `PATH`, to find other tests with this defect. Our local checks missed it because Ruff is installed there.
- Ask the user if GitHub must install Ruff and ESLint. Now, 6 tests that need them never run there.
- Real sessions of Codex, Copilot, and Devin were not tested. In Claude Code, only reads were tested, before the last two corrections.
- The root disk has about 50 MB free. Use `/dev/shm` for temporary files.
- The OX hook asks for its line of guideline names in one reply. Print it only in that reply, not in each message.

## References

- Release: https://github.com/Uraxii/dotai/pull/293
- Merged change: https://github.com/Uraxii/dotai/pull/292
- Devin feedback: https://github.com/Uraxii/dotai/issues/288
- Run record: `.ai/runs/2026-12-31-2337-fix-defect-shell-code-quality/` (`tasks.md`, `decisions.md`, `approved-changes-to-design.md`, `comments-to-remove.txt`)
- Rule: `plugins/nikki-stack/skills/principle-code-quality/SKILL.md`, section "Comments"

## Suggested skills

- `nikki-stack:pipeline`: start with its workflow `resume-work`.
- `nikki-stack:principle-code-quality`: the rule on comments. Read the section "Comments" before each edit.
- `nikki-stack:principle-naming`: for names that replace a comment.
- `nikki-stack:principle-test-behavior-not-implementation`: for a reason that must become a test.
