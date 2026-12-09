---
title: "write-readme skill: research done, plan proposed, build not started"
created_unix: "1796844309"
repository: "https://github.com/Uraxii/dotai"
branch: "ccr-dd906d39-bp48jd"
commit: "see the commit that adds this file"
previous: ""
next_session_name: "write-readme: finish article research and build skill"
---

> This handoff is a record from an earlier session. If you received it, do not edit it. To continue the chain, write a new handoff and set `previous` to this file.

## Objective

Add a new `write-readme` skill to `Uraxii/dotai`. It writes or improves a
repository README.md. It finds project facts, picks sections for the project
type, drafts, and lints. The design is based on the sources in
https://github.com/matiassingers/awesome-readme.

## Next-session focus

1. Check network access first. Fetch https://thoughtbot.com/blog/how-to-write-a-great-readme.
   If it fails, the article research is still blocked (see Open items).
2. If the network allows it, run the article research again (brief below) and
   update the plan sections 6 (lint thresholds) and `references/principles.md`.
3. Get the user's answers to the 4 open questions in `PLAN.md` section 12.
4. Start the build in the order of `PLAN.md` section 11.

Article research brief: read these 7 sources and, for each source, write
rules as imperatives, LINTABLE rules with a detection sketch, anti-patterns,
and disagreements; then a ranked synthesis. Write to
`.ai/write-readme/research/01-articles.md`. Do not invent content for a
source you cannot fetch.
- https://www.yegor256.com/2019/04/23/elegant-readme.html
- https://thoughtbot.com/blog/how-to-write-a-great-readme
- https://tom.preston-werner.com/2010/08/23/readme-driven-development.html
- https://changelog.com/posts/top-ten-reasons-why-i-wont-use-your-open-source-project
- https://www.freecodecamp.org/news/what-i-learned-from-an-old-github-project-that-won-3-000-stars-in-a-week-628349a5ee14/
- https://www.youtube.com/watch?v=vfZuFo1gTB8 (talk "Build a Better README")
- https://johnjago.com/great-docs/

## Workstream status

- Done: research on templates and specs (7 sources, 43 lint rules).
- Done: research on 102 curator notes and 17 measured example READMEs, plus
  ARCHITECTURE.md guidance (matklad, esbuild).
- Done: survey of dotai conventions (plugin registration, skill layout, lint
  output format, hooks, tests, versioning, steer markdown gate).
- Done: plan written (`PLAN.md`).
- Current: article research. Blocked by network. Stopped there.
- Remaining: user answers; article research; build (discover.py, lint,
  SKILL.md and references, hook, generator entry, CI); held-out test on 3 repos.

## Decisions and constraints

- All decisions D1-D9 are in `PLAN.md` section 1. Main ones: new plugin
  (proposed name `readme`), playbook shape, Python 3 stdlib lint with the
  `skill-quality` FAIL/WARN output format, evidence thresholds by default with
  a `--profile standard-readme` strict mode, paraphrased templates only.
- No plugin can cite a skill in another plugin (dotai root README). The skill
  must not cite `technical-writing`, `unslop`, or `ste-lint`.
- Do not pick a license for the skill. Ask the user.
- dotai CLAUDE.md: work goes to `develop` or a branch off `develop`.
  This session branch was reset to `origin/develop` for this commit.
- The plan and research files are in gitignored folders (`.ai/`,
  `.handoffs/`). They were force-added on the session branch only so that
  they survive the container. Do not merge them into `develop`.
- The user writes to the agent in ASD-STE100. Reply in ASD-STE100.

## Open items

- Network: the Default environment has Limited access with no extra hosts,
  although its description says "trusted network access". The user said the
  box should have full internet access. The agent proposed Unrestricted
  access; the user declined the approval card. Do not propose it again
  unless the user asks. The user can change it in the environment settings
  (title bar, cloud environment menu, Edit, Network access).
- The user asked to install the handoff skill "from claude-cloud". In
  `Uraxii/claude-cloud`, `claude/skills-turned-off.toml` turns `handoff` off,
  and the Default environment has no setup script, so claude-cloud setup does
  not run. The agent copied `plugins/mpocock/skills/handoff` into
  `~/.claude/skills/handoff` in the old container only. Ask the user if
  `handoff` should be removed from `skills-turned-off.toml`, and if the
  environment should run `claude-cloud/setup.sh`.
- 4 open questions for the user: `PLAN.md` section 12.

## References

- Plan: `.ai/write-readme/PLAN.md`
- Research: `.ai/write-readme/research/01-articles.md` (empty: blocked),
  `02-templates-specs.md`, `03-examples.md`
- Skill conventions: `plugins/skills/skills/skill-quality/SKILL.md`,
  `plugins/skills/skills/skill-quality/references/skill-frontmatter-template.md`
- Lint and hook models: `plugins/skills/skills/skill-quality/scripts/lint-skills.sh`,
  `plugins/skills/hooks/skill-quality-guidance`, `scripts/hook-test-assertions.sh`
- Generator: `scripts/generate-plugin-manifests.py` (PLUGINS list, `--check`)
- Steer markdown gate: `plugins/steer/hooks/block_markdown_edits.sh`
- Source list: https://github.com/matiassingers/awesome-readme

## Suggested skills

- `skills:skill-quality` (or read its SKILL.md): when writing SKILL.md and
  references, and to run `lint-skills.sh` until exit 0.
- `anthropic-skills:deep-research` or plain subagents: for the article research.
- `asd-ste100`: for replies to the user and for prose in references.
