# Skill summaries

The text for people in the README of each skill. After a change, run `python3 scripts/generate-plugin-manifests.py`.

## design-a-change

Designs a change before anyone builds it. The agent studies how the code is organized and tested. Then it chooses the simplest design that meets the requirement and fits the patterns already there.

You get a list of the important components: the file, purpose, interfaces, and dependencies of each one, and how data moves through it.

## explore-code

Finds out how existing code works before you change it. The agent starts where a feature begins and follows the calls to the end. It notes the error paths, the patterns in use, the dependencies, and the code you can reuse.

Each fact comes with a file path and line. Anything the agent did not read is marked as a guess.

## handoff

Run this when you want to stop now and continue in a new session. You can say what the next session is for.

The agent stops at a safe point and writes a handoff file with the goal, progress, decisions, and next steps. The default folder is `.ai/.handoffs/`. The reply gives you the branch and the file path for the next session.

**It commits and pushes without asking.** The unfinished work and the handoff go to a throwaway branch on your remote. Your checkout stays on that branch.

## pipeline

Start here for any work in a repository. Describe what you want. A one-line change is made at once. For anything larger, the skill picks one of [12 workflows](../../README.md#workflows), shows you the plan, and waits for your reply. Agents then explore, build, test, and review. When a workflow reaches a design or a commit, it waits for your approval.

**Devin Cloud is different.** There, agents commit and push to the branch of the run before you approve. Your approval then covers the merge or the pull request.

It needs Git and Node. The `pull-request` workflow also needs the GitHub CLI, or a GitHub tool in your agent. It keeps its records in `.ai/pipelines/`.

A one-line change is made in your current checkout. A workflow changes code in a separate Git worktree, which it does not delete. If a checkout already has the branch, it uses that checkout.

## principle-acceptance-criteria

Makes the agent agree with you on what "done" means before it builds. It writes 3 to 7 criteria. Each one says what must happen, what must not happen, and how to check it.

The agent looks up technical facts itself, but it asks you about business rules such as pricing or data retention. Small tasks get no criteria.

## principle-attack-the-premise

For when two or more fixes based on the same assumption have failed the same check. The agent stops writing fixes. It writes the assumption down in one sentence, then makes a check that would show if the assumption is false.

For example, after two longer timeouts fail, it logs where the requests really go. If the assumption holds, the agent looks elsewhere and keeps the result as evidence.

## principle-boundary-discipline

Tells the agent where to put validation and error handling: at the edges of the system, where data comes in from the command line, config files, the network, or other APIs. Code inside the system trusts its types and does not check the same data again.

Business logic goes in pure functions that do not depend on a framework, so you can test it without one.

## principle-build-the-lever

Tells the agent when to write a small script (the "lever") instead of editing by hand. There are two cases: the same edit repeats in many places, or a reviewer must run the work again to trust it, as with a migration or an analysis.

The agent does the first case by hand, then checks that the script gives the same result. All other work stays a small edit by hand.

## principle-code-quality

Coding rules for any language: size limits, types, comments, names, error handling, and common code smells. Your project's own standards and lint rules win over them.

There are also [guidelines](guidelines/) for single languages. A hook gives them to the agent one time, when it first touches a file in that language, also through the shell. After a write, the hook checks the rules that a tool can check, and gives advice. It blocks nothing.

- **Python** checks need Python 3.11 or later, and Ruff.
- **JavaScript and TypeScript** checks need ESLint and a config in your project. They find only the rules that your config turns on. They do not run after a shell command.
- **GDScript** has one check, for comments in functions. It needs no other tool.

If a check that applies does not run, the hook tells the agent.

## principle-explain-the-number

For any measurement you are about to trust, such as a speedup, a latency, or an eval result. The agent finds what limits the number, with a profile or system counters and not a guess. It then rules out other explanations: errors, cached or skipped work, unfair settings, and noise.

You get the number with its run count, its spread, and the thing that limits it.

## principle-feedback-stays-in-the-conversation

When you correct the agent, it fixes the current task and stops there. It does not turn your comment into a rule in `CLAUDE.md`, `AGENTS.md`, a skill, or a code comment. "Use a shorter name here" changes that one name.

If a lasting rule seems necessary, for example after the same correction twice, the agent suggests one in chat. You decide.

## principle-finding-needs-a-case

Keeps guesses and matters of taste out of code reviews. The agent reports a problem only when it can say "this input or situation leads to this wrong result", and only after it reads the code again. It proposes the smallest fix.

A review with no findings is a valid result. The agent then says what it checked and what it could not check.

## principle-fix-root-causes

For debugging. The agent reproduces the problem before it looks for a cause. It tests possible causes one at a time until the running code confirms one. Then it fixes that cause, and finds and fixes the same mistake elsewhere.

It does not hide a crash behind a null check.

## principle-foundational-thinking

Makes the agent choose data structures before it writes logic. It defines the core types, traces how the data is read and written, and picks structures that fit the most common use.

It also sets the order of work: remove dead code, set up what every later step needs (CI, linting, tests, shared types), then build features. Before two parts of a program share state, the agent asks what happens if both change it.

## principle-guard-the-context-window

Keeps the agent's working memory (its context window) from filling up in a long session. A full context makes its reasoning worse and can stop the work.

The agent sends large outputs and long documents to subagents, and keeps only summaries in the main session. It avoids large refactors, multi-file features, and complex debugging in the last 20% of the context.

## principle-make-operations-idempotent

Helps the agent design commands, startup steps, and processing loops that are safe to run again ("idempotent"). It asks two questions. What happens if this runs twice? What happens if the last run crashed halfway?

If the answer depends on what was left behind, the agent adds a step that repairs the state first, such as a cleanup of stale files or of locks from dead processes.

## principle-model-the-domain

Helps the agent replace scattered `if` statements and flags with one structure that matches the problem. Examples are a state machine instead of several booleans, or a lookup table instead of the same branches in many files.

If the code is already clear, local, and unlikely to grow, the skill says to leave it alone.

## principle-naming

Helps the agent choose names that make sense to someone who was not in the session. A name must say what the thing is. The skill rejects filler such as `manager`, `helper`, and `data`, and version words such as `final` and `latest`.

File names need a subject and a kind: `naming-research-findings.md`, not `findings.md`.

## principle-prove-it-works

Before the agent says a task is done, it checks the real result: it runs the feature, reads the actual value, or inspects the diff. "It compiles" and another agent's report do not count.

When it can, it leaves a script and its output so you can repeat the check. If a required check failed or could not run, the work is not ready.

## principle-pushback-criteria

Lets the agent challenge an idea or a design, but only with evidence. Valid reasons include code that is not needed, something that already exists, a broken caller, lost or exposed data, or a smaller design that meets the same need. Taste is not a reason.

You get at most 5 items. If there is nothing to challenge, the agent says so and tells you what it checked.

## principle-redesign-from-first-principles

For a new requirement that does not fit the current design. The agent asks: "If we wrote this from scratch with this requirement, what would we build?" It plans that design instead of adding a special case to the old one.

This does not mean one large rewrite. The agent makes the change in small steps, and updates every reference to it, including types, docs, and examples.

## principle-sequence-verifiable-units

Makes the agent do large jobs, such as migrations or many similar edits, one small step at a time. It checks each step before it starts the next, so a break shows up at the change that caused it.

It also orders commits and pull requests so that a reviewer can follow the proof: for example, the failing test first, then the fix.

## principle-smallest-complete-change

Makes the agent solve the whole task with the least new code. It first asks if the code needs to exist. Then it tries what the codebase, the standard library, and the installed dependencies already have. It skips features you did not ask for and names them.

It still updates the callers and tests that the change breaks. It never cuts security, accessibility, input validation, error handling that prevents data loss, or anything you asked for.

## principle-test-behavior-not-implementation

Stops the agent from writing tests that cannot catch a defect. Each test must call the code as its users do and compare the result with a fixed expected value. Tests that only check that a mock was called, or that repeat a constant, are rewritten or deleted.

Some stay, such as a test of a documented default or of an email that must not be sent. The examples are in JavaScript and TypeScript.

## principle-test-first

The agent writes a test and sees it fail for the right reason before it changes production code. For a refactor, the existing tests must pass first.

Each change gets unit, integration, and end-to-end tests, unless the plan gives a reason to skip one. Coverage must be 80 percent, or must not drop if the project started lower. Prototypes are exempt. Your project needs a test command and a coverage command.

## principle-type-system-discipline

Helps the agent use the type checker to stop bugs before the code runs. It works for any typed language.

The agent designs types that cannot hold an invalid state, and gives `UserId` and `OrderId` different types even when both are strings. It checks outside data once, where it enters. It avoids casts that hide errors, and makes the compiler fail when a new case is not handled.

## principle-when-to-ask

Decides when the agent stops for you. It asks about product choices, preferences, and business rules before the design. It also asks before actions that are hard to undo, such as a force push, deleting data, or messaging other people.

It does not stop for facts it can find or for routine steps you already requested. Questions come together, each with options and a recommendation.

## principle-write-a-readme

Helps the agent write, improve, or review a README. It collects facts from your manifests and Git, and marks what it cannot find as `TODO(ask)` instead of guessing.

For a new README, you approve the outline first. For an existing one, you choose: improve, rewrite, or findings only. The agent then runs the lint. If it trusts the repository, it also runs the safe local commands in the README. It works on Markdown files only.

## principle-write-a-skill

Helps the agent write, fix, or review a skill. It looks for common problems, such as steps with no check, unclear descriptions, and too much text, and makes the smallest repair. Lint scripts check the skill files.

It also helps you decide whether a rule belongs in text, a command-line tool, or a hook. For hooks, it includes a tested starter for Claude Code, Codex, Copilot, and Devin. The starter needs Node 22 or later.

## review-a-change

Reviews a code change for bugs, weak tests, slow code, common security problems, and errors that are silently hidden. By default it reads the uncommitted changes that `git diff` shows, or recent commits if there are none, and the code around them. Run `git add` on new files first, or name them in your request.

The agent reports a problem only if it is more than 80% sure. No findings is a valid result. One exception: a new code comment that the rules do not permit always blocks the change. After a correction, the agent checks only the earlier findings and the correction. For a deeper security check, use [`review-security`](../review-security/README.md).

## review-security

Reviews code for security problems. Use it for code that handles user input, logins, API endpoints, or sensitive data.

The agent reads the code with a checklist: the OWASP Top 10 and a list of risky patterns, such as SQL built from strings or a route with no login check. It is not a scanner. Many of the suggested fixes are for Node and web code. If it finds a secret, it reports the place, never the value.
