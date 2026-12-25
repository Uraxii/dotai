# NOTICE

This plugin contains work that is ported from MIT-licensed sources.

| Files | Source | Copyright | License |
| --- | --- | --- | --- |
| `hooks/shell-commands.mjs`, `hooks/context-size.mjs`, and in `hooks/logic/`: `any-user-rules.mjs`, `bash-destructive-command.mjs`, `bash-skip-git-hooks.mjs`, `edit-compact-suggestion.mjs`, `edit-config-protection.mjs`, `tool-loop-and-scope.mjs` | [affaan-m/everything-claude-code @ 88e768f](https://github.com/affaan-m/everything-claude-code/tree/88e768f/scripts/hooks) | (c) 2026 Affaan Mustafa | [MIT](LICENSE-ecc) |
| In `agent-roles/`, and in the files made from them in `agents/`: `explorer.md`, `designer.md`, `builder.md`, `reviewer.md`, `security-reviewer.md` | [affaan-m/everything-claude-code @ 88e768f](https://github.com/affaan-m/everything-claude-code/tree/88e768f/agents) | (c) 2026 Affaan Mustafa | [MIT](LICENSE-ecc) |
| `skills/principle-pick-a-workflow`, `skills/principle-acceptance-criteria`, `skills/principle-test-first`, `skills/workflow-add-feature`, `skills/workflow-build-from-spec`, `skills/workflow-change-feature`, `skills/workflow-fix-defect`, `skills/workflow-refactor`, and single rules in `skills/principle-prove-it-works`, `skills/principle-guard-the-context-window`, and `skills/principle-code-quality` | [affaan-m/everything-claude-code @ 88e768f](https://github.com/affaan-m/everything-claude-code/tree/88e768f/skills) | (c) 2026 Affaan Mustafa | [MIT](LICENSE-ecc) |
| The skills in `skills/` whose frontmatter `metadata.source` names pstack, `skills/principle-when-to-ask`, `skills/principle-smallest-complete-change`, and parts of `skills/principle-code-quality` | [michael-denyer/pstack-claude @ 1bfdab4](https://github.com/michael-denyer/pstack-claude/tree/1bfdab4/plugins/pstack/skills) | (c) 2026 Lauren Tan, (c) 2026 Michael Denyer | [MIT](LICENSE-pstack) |
| `hooks/logic/edit-code-quality.mjs`, `hooks/code-quality/`, and `skills/principle-code-quality/guidelines/` | the `principle-code-quality` skill in [Uraxii/dotai `plugins/pstack` @ 4e60012](https://github.com/Uraxii/dotai/tree/4e60012/plugins/pstack/skills/principle-code-quality), a fork of [michael-denyer/pstack-claude @ 1bfdab4](https://github.com/michael-denyer/pstack-claude/tree/1bfdab4/plugins/pstack) | (c) 2026 Lauren Tan, (c) 2026 Michael Denyer | [MIT](LICENSE-pstack) |
| `skills/principle-smallest-complete-change`, `skills/principle-finding-needs-a-case`, `skills/principle-pushback-criteria` | [DietrichGebert/ponytail 5.4.0](https://github.com/DietrichGebert/ponytail) | (c) 2026 DietrichGebert | [MIT](LICENSE-ponytail) |

The files are written again and are much smaller than the source, with these exceptions and those of the next section. In `hooks/code-quality/`, `eslint-loaded.cjs` and `python/` are copies with small changes. The files in `skills/principle-code-quality/guidelines/` are copies with no change.

## Text from pstack

The body of these 16 skills is the text of the skill with the same name in [`plugins/pstack/skills/` @ 5a1d921](https://github.com/Uraxii/dotai/tree/5a1d921/plugins/pstack/skills): `principle-attack-the-premise`, `principle-boundary-discipline`, `principle-build-the-lever`, `principle-code-quality`, `principle-explain-the-number`, `principle-fix-root-causes`, `principle-foundational-thinking`, `principle-guard-the-context-window`, `principle-make-operations-idempotent`, `principle-model-the-domain`, `principle-naming`, `principle-prove-it-works`, `principle-redesign-from-first-principles`, `principle-sequence-verifiable-units`, `principle-test-behavior-not-implementation`, `principle-type-system-discipline`. The changes are:

- A reference to a pstack skill, playbook, or script that this plugin does not have is cut, or it names the equivalent in this plugin.
- `principle-build-the-lever`: the smallest change is the default, and the text on fan-out to subagents is cut.
- `principle-code-quality`: one sentence each is added from the pstack skills `principle-separate-before-serializing-shared-state`, `principle-migrate-callers-then-delete-legacy-apis`, and `principle-minimize-reader-load`. The rules on the file limit, error messages, secrets, N+1 queries, and unbounded queries are added from ECC `rules/common/coding-style.md`, `rules/common/security.md`, and `agents/code-reviewer.md`. One line on `shortcut:` comments is added.
- `principle-guard-the-context-window`: two lines on the compact and handoff notices are added, and the rule on the last 20% of the context window from ECC `rules/common/performance.md`.
- `principle-prove-it-works`: the rule on a required check that did not run is added from ECC `skills/verification-loop/SKILL.md`.
- `principle-sequence-verifiable-units`: one sentence on Gate 2 is added.

The file extensions in `hooks/code-quality/languages.json` come from [`languages.yml` of GitHub Linguist @ 17441c4](https://github.com/github-linguist/linguist/blob/17441c4584414d7f72ceec15c17126247fd25daf/lib/linguist/languages.yml).
