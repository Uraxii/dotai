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

The files are written again and are much smaller than the source, with these exceptions. In `hooks/code-quality/`, `eslint-loaded.cjs` and `python/` are copies with small changes. The files in `skills/principle-code-quality/guidelines/` are copies with no change.

The file extensions in `hooks/code-quality/languages.json` come from [`languages.yml` of GitHub Linguist @ 17441c4](https://github.com/github-linguist/linguist/blob/17441c4584414d7f72ceec15c17126247fd25daf/lib/linguist/languages.yml).
