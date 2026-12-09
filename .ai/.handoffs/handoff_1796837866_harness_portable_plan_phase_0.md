---
title: "Harness-portable skills and bash/PowerShell hooks: plan done, start phase 0"
created_unix: "1796837866"
repository: "https://github.com/Uraxii/dotai"
branch: "main"
commit: "5f2d8ec"
previous: ""
next_session_name: "dotai harness portability: phase 0 facts"
---

> This handoff is a record from an earlier session. If you received it, do not edit it. To continue the chain, write a new handoff and set `previous` to this file.

## Objective

Make every dotai skill work on every supported harness (Claude Code, Codex, Copilot CLI, Devin, Pi, opencode, Hermes, skills.sh targets). Make hooks declare and support `bash`, `ps-5.1`, and `ps-7`. Give each harness its own guidance, profile, fixtures, and tests, so that an agent asked to "add support for harness Y" has everything it needs and one check that says when it is done. Enforce all of this in CI.

The full plan is in `.ai/plans/harness-portable-skills-and-hooks/` (start at `README.md`). Do not copy it into other files. Read the section you need.

## Next-session focus

Start phase 0 ("Facts", in `phases.md`): write `harness.json` and capture fixtures for the 8 current harnesses. Pilot on Codex. For each harness, confirm with docs or a live run: event names, matcher names, root variables, config home, output envelopes, the Windows manifest field, and which of `ps-5.1` / `ps-7` it can start. Record a source for each field.

After phase 0, phases P (prototype) and R (break-detection research) run in parallel. Then gate 12.2 decides go or no-go.

## Workstream status

- Done: the plan, after six owner review rounds. Owner decisions Q1 to Q6 are recorded in `owner-decisions.md`.
- Current: nothing in progress. No code has been written. No branch has been created.
- Remaining: phases 0, P, R, then 1 to 6 after the gate. Phase F (Windows CI) waits for the owner.

## Decisions and constraints

- All data files are JSON, each with a JSON Schema. The owner rejected TOML.
- Each plugin has one `plugin.spec.json`. It holds the plugin's requirements and its hooks. Each hook declares `shells`. `ps-5.1` without `ps-7` is not allowed.
- No Windows CI yet. Until phase F, CI checks `ps-5.1` with static rules only.
- Prototype on several plugins (`personal-instructions`, `shunt`, `steer`, `pstack` `session-start`, plus a stub harness) before the full rollout.
- The `add-harness` skill lives in `.agents/skills/add-harness/`. Only the owner edits `CLAUDE.md` and `AGENTS.md`. Ask the owner to add the pointer lines to them.
- Staleness: there is no age check. Phase R decides if CI can detect harness breaking changes. If no reliable signal works without per-harness code, drop all staleness ideas.
- Adding a harness must stay easy. Detectors and checks may use only `harness.json` fields, with no per-harness code.
- Repo rules: work goes on a branch from `develop`, and PRs go into `develop`. `main` changes only by a merge from `develop`. The session's assigned branch name was `ccr-a43b1f1a-l18nj0`. Branch it from `develop`.
- Owner style preferences: put tables and diagrams in plan documents. Write replies in ASD-STE100.

## Open items

- Phase 0 unknowns: does Claude Code on Windows run hooks only through Git Bash, or can it run PowerShell? What is Copilot's path for repo-local skills? Does mise have a backend for `pwsh` and `check-jsonschema`? What are Devin's Windows behavior and envelopes?
- Mermaid diagrams in the plan have not been rendered or checked.
- The PowerShell start-time figure in `risks.md` is a guess. Measure it in phase P (gate X3).
- Phase R needs deeper git history. The clone is shallow, so run a bounded fetch, for example `git fetch --depth=1000 origin develop`.
- The plan is in `.ai/`, which git ignores. It is not committed. Ask the owner if it should be committed somewhere.

## References

- Plan index: `.ai/plans/harness-portable-skills-and-hooks/README.md`
- Phases, prototype scope, gate, port order: `.ai/plans/harness-portable-skills-and-hooks/phases.md`
- Research R: `.ai/plans/harness-portable-skills-and-hooks/break-detection-research.md`
- Owner decisions: `.ai/plans/harness-portable-skills-and-hooks/owner-decisions.md`
- Existing code the plan builds on: `scripts/generate-plugin-manifests.py`, `scripts/lint-hook-references.sh`, `scripts/run-hook-tests.sh`, `scripts/smoke/support.py`, `plugins/*/hooks/run-hook.cmd`, `plugins/pstack/hooks/session-start.ps1`, `plugins/skills/skills/skill-quality/`, `plugins/pstack/skills/poteto-mode/references/*-tools.md`
- CI: `.github/workflows/ci.yml`, `mise.toml`

## Suggested skills

- `pstack:poteto-mode`: required routing. Phase 0 is research, and phase P uses the Prototype playbook.
- `pstack:figure-it-out`: the work is multi-phase and the owner will review it later.
- `pstack:show-me-your-work`: keep a decision trail across the phases.
- `skills:skill-quality`: use it when you write the `add-harness` skill and the templates.
- `pstack:principle-naming`: use it for the many new files and folders.
- `asd-ste100:asd-ste100`: the owner wants replies in Simplified Technical English.
