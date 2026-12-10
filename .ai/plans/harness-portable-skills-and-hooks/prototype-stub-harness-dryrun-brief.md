# Phase P dry run brief: add a stub harness from the add-harness skill (gate X5)

Audience: the coordinator, then the fresh agent. Section 1 is for the coordinator. Section 2 is the exact text to send to the fresh agent.

## 1. Coordinator setup

| # | Step | Why |
|---|---|---|
| 1 | Create a new worktree from the local branch `prototype/phase-p-stub-harness` (its head commit). | The skill, `_template/` and `check-harness.py` exist only on this branch. |
| 2 | Start one fresh agent in that worktree. It must not be the author of the skill. Give it section 2, unchanged. | Gate X5 needs an agent that has only the skill. |
| 3 | Make sure the agent can edit Markdown outside `.ai/` (`harnesses/quill/GUIDE.md`, `harnesses/quill/fixtures/README.md`, `README.md`). The steer hook blocks this unless the owner's latest message says "markdown" or names the file. | If the hook blocks, the skill tells the agent to stop and ask. Record that as a finding, not a skill failure. |
| 4 | Do not answer questions about the plan. Answer only with facts from the fact sheet in section 2, or "no data". | A plan answer gives the agent context that the skill must give. |
| 5 | After the run, collect: the agent's report, `git -C <worktree> status --short`, `git -C <worktree> diff`, and `python3 scripts/check-harness.py quill; echo exit=$?`. Delete the worktree. Do not merge it. | Evidence for gate X5. |

### Pass and fail for X5

| Result | Meaning |
|---|---|
| Exit 0, no help beyond the fact sheet, and each fact sheet item is in `harness.json` or `GUIDE.md` with a source | X5 go. |
| Exit 0, but sections are empty or facts are missing | X5 change. The checker passes on a marker-only fill (measured, see the report). Plan change C5 applies. |
| Exit 1, or the agent needed plan answers | X5 change. Fix the skill at the step where the agent stopped. |

## 2. Text to send to the fresh agent

```text
Add support for a new agent harness to this repository. The harness is "Quill CLI". Its folder id is `quill`.

Use only this skill to do the work: `.agents/skills/add-harness/SKILL.md`. Read it first and follow its steps in order. You can read any file that the skill names. Do not read `.ai/plans/` or `.ai/.handoffs/`.

Quill is a test harness. It does not exist on the internet, and you cannot install it. The fact sheet below replaces the documentation research and the live run. Treat each line as a fact from the source "Quill docs", URL https://quill.example.invalid/docs, checked 2026-12-10. If you need a fact that is not in the sheet, treat it as not known (unverified), and continue.

Quill fact sheet:
- Product name: Quill CLI.
- Package: npm:@example/quill. Version 0.4.2. Binary: quill.
- Quill reads SKILL.md folders only. It has no hooks, no agent files, no extension API.
- Install one dotai plugin: quill skills add Uraxii/dotai/plugins/<plugin>
- Project skill folder: .quill/skills. User skill folder: ~/.config/quill/skills.
- Frontmatter: name and description are required. Quill honors name and description. Quill ignores allowed-tools.
- Quill reads only the first 200 lines of a SKILL.md file. Lines after 200 are dropped without a warning.
- Windows: Quill copies skill folders. It does not make symlinks.
- Tools: shell is "run_shell", read-file is "read_file", edit-file is "edit_file". Quill has no ask-user tool.
- CI: the Quill CLI is not available in CI.

Rules:
- Do not commit, push, or open a pull request.
- Do not edit CLAUDE.md or AGENTS.md.
- If a hook blocks an edit, stop and tell me which file and which hook. Do not go around it.

When you finish, or when you stop, reply with:
1. The last output of `python3 scripts/check-harness.py quill`, and its exit code.
2. Each step of the skill, and for each: done or not done, and any text in the skill that was unclear, wrong, or missing.
3. Each question you had that the skill did not answer.
4. Each fact from the fact sheet that you could not put in harness.json, and why.
```
