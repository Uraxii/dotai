---
name: workflow-author-skill
description: "Playbook of the author-skill workflow, to write or change a skill, an agent file, or a workflow. Read it after principle-pick-a-workflow selects author-skill."
user-invocable: false
metadata:
  version: 1.0.0
  author: Uraxii
  homepage: https://github.com/Uraxii/dotai
---

# author-skill

Use this workflow when the result is a skill, an agent file, or a workflow file. The reader of that file is an agent, so the work is done when an agent can find the file and follow it.

`principle-pick-a-workflow` holds the tiers, the gates, the failure path, and the run directory. If the change is mainly code, such as a hook, use the workflow that fits the code.

## Stages

Copy this list verbatim into the task list:

1. Intake (you): restate the request. Name the file to write or change, and the situation in which an agent must read it.
2. Ground (`explorer`): find the files that already cover the subject, the conventions of the files next to it, and each file that names it.
3. Clarify (you): ask what is open, and write the criteria by `principle-acceptance-criteria`.
4. Draft (`builder`): write the file by the rules for skill authors.
5. Lint (`builder`): run the linter, the checks of the repository for these files, and the tests of each script that changed.
6. Review (`reviewer`): check the file against the criteria, the rules for skill authors, and the conventions of the repository.
7. Commit (you): Gate 2, then commit.

- **Clarify** at the trivial and small tiers runs only when it is relevant. If not, skip it with the reason.
- **Design** is not in the list. Add it after Clarify when the structure is an open choice, for example one skill or several. The `architect` and the `critic` do it, and Gate 1 applies.
- **Draft and Review** need the path of this file in the brief, for the rules below.
- **The test policy** does not apply to a file that is only text. Skip it with the reason. A script in the skill is code, and the policy applies to it.
- **`security-reviewer`** also reviews when the file touches a security trigger, for example a script that uses secrets or calls an external API.

## Lint

Give this command to the `builder`, with the directory of this skill and each file or directory that changed:

```
node <directory of this skill>/scripts/lint-skill-files.mjs <file or directory>...
```

It checks that the necessary keys are there, that each named file exists, and that each local link works. It prints one line for each problem. Exit code 0 is a pass, 1 is a failure, and 2 means that it checked nothing, which is not a pass.

A failure in Lint, or a blocking finding in Review, goes back to Draft. Then Lint and Review run again.

## Result

The file, a linter run with no problem, and the review findings. Gate 2 is the only gate, unless Design ran.

## Rules for skill authors

- **One purpose for each file.** If a skill already covers the subject, change that skill.
- **The description decides if the file loads.** Say what the file is for and when to use it, in the words that a request uses. Name each situation one time.
- **Make each step checkable.** Write it as a command, with a condition that tells the agent that the step is done.
- **State the target,** not the fault. Keep a prohibition for a hard limit.
- **One source for each fact.** Name the file that has it. Do not copy what the agent can find with one command.
- **Simplify prompts.** Remove redundant instructions and excessive templates. When in doubt, delete. Keep only text that changes a decision.
- **When a reference has no new content, delete it.** Do not leave a stub.
- **Make the smallest repair** when you change a file that works.
- **Edit the source of a generated file,** then run its generator.
