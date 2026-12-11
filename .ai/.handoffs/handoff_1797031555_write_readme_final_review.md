---
title: "write-readme skill: built, 3 review rounds fixed, round 3 not reviewed"
created_unix: "1797031555"
repository: "https://github.com/Uraxii/dotai"
branch: "ccr-aa29a334-beqvv7"
commit: "ad2b676"
previous: ".handoffs/handoff_1796844309_write_readme_skill_plan.md"
next_session_name: "write-readme: final review and merge prep"
---

> This handoff is a record from an earlier session. If you received it, do not edit it. To continue the chain, write a new handoff and set `previous` to this file.

## Objective

Add a `readme` plugin with one skill, `write-readme`, to `Uraxii/dotai`.
The skill writes or improves a repository README.md. It finds project
facts (`discover.py`), picks sections for the project type, drafts, and
lints (`readme-lint.py`). A PostToolUse hook lints each README edit.
Spec: `.ai/write-readme/PLAN.md`.

## Next-session focus

1. Run one fresh, independent review of the round 3 commits `b885d99` and
   `ad2b676` (fix list: `.ai/write-readme/fix-round-3.md`). Do not review
   your own work: use a fresh subagent. Earlier reviews found fewer
   problems each round, so stop when only nits remain.
2. Fix the findings in a fresh subagent. Prove each test fails before its
   fix. Run `mise run ci` and
   `plugins/skills/skills/skill-quality/scripts/lint-skills.sh
   plugins/readme/skills/write-readme` to green.
3. Ask the user how to merge (see Open items: `.ai/` files and the
   `develop` collision). Do not open a PR unless the user asks.

## Workstream status

- Done: article research (6 of 7 sources; section 13 of PLAN.md lists the
  accepted deltas).
- Done: build of all units in PLAN.md section 11: `discover.py`,
  `readme-lint.py` with `readme_lint/` (34 check ids, `--profile
  standard-readme`, `--type docs|collection`), SKILL.md, 6 references,
  3 examples, hook for Claude, Codex, and Copilot, generator entry, root
  README rows. `mise run ci` passed.
- Done: held-out check on sindresorhus/ky, sharkdp/hyperfine,
  pre-commit/pre-commit-hooks (and jd/tenacity as an RST probe).
- Done: 3 review rounds and 3 fix rounds (`fix-round-1.md` to
  `fix-round-3.md` in `.ai/write-readme/`). Round 3 closed a security risk:
  `discover.py` now passes `-c core.fsmonitor=false` to every git call.
- Current: round 3 has no independent review. Stopped there.
- Remaining: final review and fixes; merge decision; optional smoke test
  `scripts/smoke/test_claude_readme_lint.py` (PLAN section 9).

## Decisions and constraints

- User decisions: plugin name `readme`; license is "same as dotai". dotai
  has no root LICENSE and its own plugins have no `license` field, so the
  skill has none. Default lint profile = evidence thresholds; strict mode
  = `--profile standard-readme`.
- User decision (this session): work goes on a feature branch off `main`,
  not `develop`, because another rewrite runs on `develop`. Collisions
  are handled later. The session branch is on top of `origin/main`.
- No plugin may cite a skill in another plugin (D7).
- The hook always exits 0, never blocks, passes no untrusted input to a
  shell, lints only regular non-symlink files under the session cwd, and
  runs `python3 -I` with Python 3.11 or later.
- A Markdown-edit hook blocks `.md` edits outside `.ai/` unless the user
  asks. The user approved the Markdown edits made in round 3.
- Generated files come only from `scripts/generate-plugin-manifests.py`.
- The user writes in ASD-STE100. Reply in ASD-STE100.

## Open items

- `.ai/write-readme/` and `.handoffs/` files are force-added on this branch
  only. The first handoff says: do not merge them into `develop`. Remove
  them before any merge, or ask the user.
- Possible collision with the user's rewrite on `develop`.
- Known small gaps not fixed: HTML `<code>` in uncommon heading shapes was
  fixed only for `<code>`; the hook's own `git rev-parse` call does not
  pass `core.fsmonitor=false` (the reviewer tested that `rev-parse` runs
  no fsmonitor on git 2.43, but it is untested on other versions).
- The hook runs without `--type`, so a collection README can get a false
  `usage` FAIL. SKILL.md step 5 and the hook text tell the agent to rerun
  with `--type`.
- The 2024 talk "Build a Better README" was not read (YouTube sign-in).
- Earlier open item, still unanswered: should `handoff` be removed from
  `claude/skills-turned-off.toml` in `Uraxii/claude-cloud`?

## References

- Plan: `.ai/write-readme/PLAN.md` (sections 12 and 13 hold answers and
  deltas).
- Research: `.ai/write-readme/research/01-articles.md`,
  `02-templates-specs.md`, `03-examples.md`.
- Fix lists: `.ai/write-readme/fix-round-1.md`, `fix-round-2.md`,
  `fix-round-3.md`.
- Code: `plugins/readme/` (skill, scripts, tests, hooks).
- Commits on the branch, from `origin/main` (`5f2d8ec`): `93cbe79`,
  `1dae177`, `e840210` (docs); `2655c3e` (skill and lint); `2631db5`
  (hook and registration); `dcabc48`, `dd4da47`, `b885d99`, `ad2b676`
  (fix rounds).
- Previous handoff: `.handoffs/handoff_1796844309_write_readme_skill_plan.md`.

## Suggested skills

- `pstack:poteto-mode`: routing, and the rule that reviewers are fresh
  agents.
- `code-review` or a fresh `pstack:poteto-agent` reviewer: for the round 3
  review.
- `skills:skill-quality`: if SKILL.md or references change.
- `asd-ste100:asd-ste100`: for replies to the user and prose in references.
