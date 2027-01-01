# NOTICE

This plugin contains work that is ported from MIT-licensed sources.

| Files | Source | Copyright | License |
| --- | --- | --- | --- |
| `hooks/shell-commands.mjs`, `hooks/context-size.mjs`, and in `hooks/logic/`: `any-user-rules.mjs`, `bash-destructive-command.mjs`, `bash-skip-git-hooks.mjs`, `edit-compact-suggestion.mjs`, `edit-config-protection.mjs`, `tool-loop-and-scope.mjs` | [affaan-m/everything-claude-code @ 88e768f](https://github.com/affaan-m/everything-claude-code/tree/88e768f/scripts/hooks) | (c) 2026 Affaan Mustafa | [MIT](LICENSE-ecc) |
| In `agent-roles/`, and in the files made from them in `agents/`: `explorer.md`, `architect.md`, `programmer.md`, `diagnoser.md`, `verifier.md`, `reviewer.md`, `security-reviewer.md` | [affaan-m/everything-claude-code @ 88e768f](https://github.com/affaan-m/everything-claude-code/tree/88e768f/agents) | (c) 2026 Affaan Mustafa | [MIT](LICENSE-ecc) |
| `skills/explore-code`, `skills/design-a-change`, `skills/review-a-change`, `skills/review-security` | [affaan-m/everything-claude-code @ 88e768f](https://github.com/affaan-m/everything-claude-code/tree/88e768f/agents) | (c) 2026 Affaan Mustafa | [MIT](LICENSE-ecc) |
| `skills/pipeline`, `skills/principle-acceptance-criteria`, `skills/principle-test-first`, in `skills/pipeline/references/`: `add-feature.md`, `build-from-spec.md`, `change-feature.md`, `fix-defect.md`, `refactor.md`; and single rules in `skills/principle-prove-it-works`, `skills/principle-guard-the-context-window`, and `skills/principle-code-quality` | [affaan-m/everything-claude-code @ 88e768f](https://github.com/affaan-m/everything-claude-code/tree/88e768f/skills) | (c) 2026 Affaan Mustafa | [MIT](LICENSE-ecc) |
| The skills in `skills/` whose frontmatter `metadata.source` names pstack, in `skills/pipeline/references/`: `improve-performance.md`, `investigate.md`, `plan-project.md`, `prototype.md`, `pull-request.md`, `resume-work.md`; `skills/handoff`, `skills/principle-when-to-ask`, `skills/principle-smallest-complete-change`, parts of `skills/principle-code-quality`, and two sections of `skills/review-a-change` | [michael-denyer/pstack-claude @ 1bfdab4](https://github.com/michael-denyer/pstack-claude/tree/1bfdab4/plugins/pstack/skills) | (c) 2026 Lauren Tan, (c) 2026 Michael Denyer | [MIT](LICENSE-pstack) |
| `hooks/logic/edit-code-quality.mjs`, `hooks/code-quality/`, and `skills/principle-code-quality/guidelines/` | the `principle-code-quality` skill in [Uraxii/dotai `plugins/pstack` @ 4e60012](https://github.com/Uraxii/dotai/tree/4e60012/plugins/pstack/skills/principle-code-quality), a fork of [michael-denyer/pstack-claude @ 1bfdab4](https://github.com/michael-denyer/pstack-claude/tree/1bfdab4/plugins/pstack) | (c) 2026 Lauren Tan, (c) 2026 Michael Denyer | [MIT](LICENSE-pstack) |
| `skills/handoff` | the `handoff` skill in [Uraxii/dotai `plugins/mpocock` @ 5a1d921](https://github.com/Uraxii/dotai/tree/5a1d921/plugins/mpocock/skills/handoff), rewritten from [mattpocock/skills @ abeeaf9](https://github.com/mattpocock/skills/tree/abeeaf95660ba9e8b7c753eb38f441ca707a8823/skills/productivity/handoff) | (c) 2026 Matt Pocock | [MIT](LICENSE-mpocock) |
| `skills/principle-smallest-complete-change`, `skills/principle-finding-needs-a-case`, `skills/principle-pushback-criteria` | [DietrichGebert/ponytail 5.4.0](https://github.com/DietrichGebert/ponytail) | (c) 2026 DietrichGebert | [MIT](LICENSE-ponytail) |

The files are written again and are much smaller than the source, with these exceptions and those of the next three sections. In `hooks/code-quality/python/`, `code_quality.py` is a shorter copy. The files in `skills/principle-code-quality/guidelines/` are copies, with a metadata change in three: `py-comprehension-one-for.md` and `ts-enum-no-enum.md` have no `keywords`, and `cs-typing-no-dynamic.md` has the severity `warn`. `gd-comment-no-body-comments.md` has a detector, its second line is new, and the exception for `# TODO` is cut. These files have new text for the rule on comments: `ts-typing-no-any.md`, `ts-typing-no-non-null-assertion.md`, `gd-doc-caller-facts.md` (was `gd-doc-why-only.md`), and `py-typing-ignore-needs-code.md` (was `py-typing-ignore-needs-reason.md`). `all-comment-none.md` is new.

## Text from pstack

The body of these 16 skills is the text of the skill with the same name in [`plugins/pstack/skills/` @ 5a1d921](https://github.com/Uraxii/dotai/tree/5a1d921/plugins/pstack/skills): `principle-attack-the-premise`, `principle-boundary-discipline`, `principle-build-the-lever`, `principle-code-quality`, `principle-explain-the-number`, `principle-fix-root-causes`, `principle-foundational-thinking`, `principle-guard-the-context-window`, `principle-make-operations-idempotent`, `principle-model-the-domain`, `principle-naming`, `principle-prove-it-works`, `principle-redesign-from-first-principles`, `principle-sequence-verifiable-units`, `principle-test-behavior-not-implementation`, `principle-type-system-discipline`. The changes are:

- A reference to a pstack skill, playbook, or script that this plugin does not have is cut, or it names the equivalent in this plugin.
- `principle-build-the-lever`: the smallest change is the default, and the text on fan-out to subagents is cut.
- `principle-code-quality`: one sentence each is added from the pstack skills `principle-separate-before-serializing-shared-state`, `principle-migrate-callers-then-delete-legacy-apis`, and `principle-minimize-reader-load`. The rules on the file limit, error messages, secrets, N+1 queries, and unbounded queries are added from ECC `rules/common/coding-style.md`, `rules/common/security.md`, and `agents/code-reviewer.md`. The text on comments is new: no comments, and a test for docstrings. The pstack step `no-comments` is not in this plugin. The review does that work. The text in "Guidelines and hooks" describes the hook of this plugin.
- `principle-guard-the-context-window`: one line on the compact notice is added, and the rule on the last 20% of the context window from ECC `rules/common/performance.md`.
- `principle-prove-it-works`: the rule on a required check that did not run is added from ECC `skills/verification-loop/SKILL.md`.
- `principle-sequence-verifiable-units`: one sentence on the approval of a commit is added.
- `principle-fix-root-causes`: "Find the cause" is added, from ECC `skills/orch-fix-defect`.

## Text of the main agent

`agents/claude/zakia.md` is a copy of [`plugins/pstack/agents/zakia.md` in Uraxii/dotai @ a0e4bfa](https://github.com/Uraxii/dotai/blob/a0e4bfa/plugins/pstack/agents/zakia.md), with two changes:

- The `skills` entry `pstack:poteto-mode` is `nikki-stack:pipeline`.
- The skill to load first is `pipeline`, not `poteto-mode`.

## Text of the hand-off and the pickup

The skill `handoff` and the workflow `resume-work` are the text of their sources in [Uraxii/dotai @ 5a1d921](https://github.com/Uraxii/dotai/tree/5a1d921/plugins). In both, "resume note" is changed to "handoff". The other changes are:

- `skills/handoff/SKILL.md`, from pstack `playbooks/pause-safely.md`, then mpocock `skills/handoff/SKILL.md`. `skills/handoff/references/handoff-template.md` is a copy with no change.
  - Cut from pstack: the sentences on the checkpoint directory, on `resume.mjs`, and on a show-me-your-work trail, because this plugin does not have them. Also cut: the `wip:` commit on the current branch, because the throwaway branch replaces it.
  - Moved: "Make the work durable" is the last step, so that the commit includes the handoff. The pstack "Reply" is in "Deliver the handoff".
  - Moved: the rules on a handoff in the earlier skill `principle-pick-a-workflow` are in "The run".
  - The default directory is `.ai/.handoffs/`, not `.handoffs/`.
  - New text, in the last step: commit the work that the pickup needs, with the handoff, to a throwaway branch and push it, but not the entire `.ai` folder.
- `skills/pipeline/references/prototype.md`, the step Record: one rule, "Capture it when done", from mpocock `skills/prototype/SKILL.md` ((c) 2026 Matt Pocock, [MIT](LICENSE-mpocock)). Cut: "Fold any validated decision into the real code, then", because the `add-feature` run does that.
- `resume-work.md`, from pstack `playbooks/session-pickup.md`.
  - The first sentence names the handoff, not the checkpoint of `resume.mjs`, and "pointer" is changed to "handoff".
  - Cut: the sentence on what a checkpoint read gives, and the pointer to the rules on human rulings in the pstack `why` skill.
  - New text: "Fetch the throwaway branch that the handoff names."

## Text from the ECC agents

Four skills are the text of ECC agent files. Each frontmatter, "Prompt Defense Baseline", output format, and sentence on the role of the agent is cut. The headings `Tests` and `Silent Failures` are new. The other changes are:

- `explore-code`, from `agents/code-explorer.md`: the "Analysis Process". The last line, on a path for each fact, is added.
- `design-a-change`, from `agents/code-architect.md`: the "Process". Cut: "Build Sequence", because it puts the tests after the code.
- `review-a-change`:
  - From `agents/code-reviewer.md`: "Review Process", "Confidence-Based Filtering", "Common False Positives", and "Review Checklist". Cut sections: "React/Next.js Patterns", "Node.js/Backend Patterns", "Best Practices (LOW)", "Approval Criteria", "Project-Specific Guidelines", and "AI-Generated Code Review Addendum". Cut lines: the size and nesting limits, because `principle-code-quality` has stricter ones; React re-renders; the pointer to the output format; and the paragraph on manufactured findings.
  - From `agents/pr-test-analyzer.md`: the "Analysis Process". Cut section: "Coverage Gaps".
  - From `agents/silent-failure-hunter.md`: the "Hunt Targets".
  - From pstack `skills/interrogate/references/lead-judgment.md`: "Nitpick Gravity" and "Hypothetical vs. Actual". They replace the paragraph on manufactured findings.
  - "Do not nit-pick", "A New Comment Is Blocking", and the paragraph on a second round are new text. The false positive on a missing `await` does not name a comment.
- `review-security`, from `agents/security-reviewer.md`: "OWASP Top 10 (2025) Check", "Code Pattern Review", "Key Principles", and "Common False Positives". The paragraph on a second round is new. Cut sections: "Core Responsibilities", "Analysis Commands", "Initial Scan", "Emergency Response", "When to Run", "Success Metrics", and "Reference" with the "Remember" line. One sentence of "Initial Scan" stays, below the "Code Pattern Review" table: a found secret is reported by place and kind, never by value.

The file extensions in `hooks/code-quality/languages.json` come from [`languages.yml` of GitHub Linguist @ 17441c4](https://github.com/github-linguist/linguist/blob/17441c4584414d7f72ceec15c17126247fd25daf/lib/linguist/languages.yml).

## Skills copied from other plugins of this repository

- `skills/principle-write-a-skill`: a copy of `plugins/skills/skills/skill-quality` with a new name and four more rules. (c) Uraxii.
- `skills/principle-write-a-readme`: a copy of `plugins/readme/skills/write-readme` at `3a1f471`, from pull request 274, with a new name. The sentence on an edit hook is cut, because this plugin does not have that hook. (c) Uraxii.

## Copy of secretlint

`hooks/secretlint/secretlint.bundle.mjs` is built from these packages, so that no user must install them. The license texts are in [`hooks/secretlint/licenses-of-bundled-packages.txt`](hooks/secretlint/licenses-of-bundled-packages.txt).

| Package | License |
| --- | --- |
| [`@secretlint/core` and `@secretlint/profiler` 15.5.0, `@secretlint/secretlint-rule-preset-recommend` 13.1.0](https://github.com/secretlint/secretlint) | MIT |
| `@textlint/regexp-string-matcher` 2.0.4, `picomatch` 4.0.7 | MIT |
| `lodash.sortby`, `lodash.uniq`, `lodash.uniqwith`, and `escape-string-regexp`, as the preset has them inside | MIT |
| `structured-source` 4.0.0, `boundary` 2.0.0 | BSD-2-Clause |

## Sources of the workflows

The files are in `skills/pipeline/references/`.

| File | Source | Author |
| --- | --- | --- |
| `add-feature.md` | <https://github.com/affaan-m/everything-claude-code/tree/88e768f/skills/orch-add-feature> | Uraxii, Affaan Mustafa |
| `build-from-spec.md` | <https://github.com/affaan-m/everything-claude-code/tree/88e768f/skills/orch-build-mvp> | Uraxii, Affaan Mustafa |
| `change-feature.md` | <https://github.com/affaan-m/everything-claude-code/tree/88e768f/skills/orch-change-feature> | Uraxii, Affaan Mustafa |
| `fix-defect.md` | <https://github.com/affaan-m/everything-claude-code/tree/88e768f/skills/orch-fix-defect> | Uraxii, Affaan Mustafa |
| `improve-performance.md` | <https://github.com/michael-denyer/pstack-claude/tree/1bfdab4/plugins/pstack/skills/poteto-mode/playbooks/perf-issue.md> | Uraxii, Michael Denyer |
| `investigate.md` | <https://github.com/michael-denyer/pstack-claude/tree/1bfdab4/plugins/pstack/skills/poteto-mode/playbooks/investigation.md> | Uraxii, Michael Denyer |
| `plan-project.md` | <https://github.com/michael-denyer/pstack-claude/tree/1bfdab4/plugins/pstack/skills/poteto-mode/playbooks/multi-phase-plan.md> | Uraxii, Michael Denyer |
| `prototype.md` | <https://github.com/michael-denyer/pstack-claude/tree/1bfdab4/plugins/pstack/skills/poteto-mode/playbooks/prototype.md> | Uraxii, Michael Denyer |
| `pull-request.md` | <https://github.com/michael-denyer/pstack-claude/tree/1bfdab4/plugins/pstack/skills/poteto-mode/playbooks/opening-a-pr.md> | Uraxii, Michael Denyer |
| `refactor.md` | <https://github.com/affaan-m/everything-claude-code/tree/88e768f/skills/orch-refine-code> | Uraxii, Affaan Mustafa |
| `resume-work.md` | <https://github.com/Uraxii/dotai/blob/5a1d921/plugins/pstack/skills/poteto-mode/playbooks/session-pickup.md> | Michael Denyer |

The text of the earlier stage files is now in these workflow files and in `skills/pipeline/SKILL.md`. It has the sources of the workflow that it is in. `skills/pipeline/SKILL.md` comes from <https://github.com/affaan-m/everything-claude-code/tree/88e768f/skills/orch-pipeline>.
