# Skill frontmatter template

Copy this block to the top of `SKILL.md` and replace the sample values.
Keep `name` and `description`. For dotai, also keep `metadata.version`.
Remove optional lines you do not use. Use harness-specific fields only if
the target harness supports them.

Ask the user which license to use when creating the skill. Add `license`
only if the user chooses one. Do not select a default license.

```yaml
---
name: skill-name
description: >-
  Performs the task. Use when the user asks for the task.
# license: "<license name or bundled license file>" # Use when the user selects a license.
# compatibility: "Requires <runtime> <min version>+ and <tool> <min version>+." # Use when the skill needs a runtime, tool, or access. Name each runtime and each non-POSIX tool with its minimum version, for example "Requires Python 3.12+". POSIX utilities, such as awk, grep, and sed, are exempt.
# user-invocable: false # Use when users should not be able to invoke the skill directly in Claude Code.
# disable-model-invocation: true # Use when Claude Code must not invoke the skill on its own.
# paths: ["**/*.ext"] # Use when matching file globs should activate the skill.
# allowed-tools: "<tool names or rules>" # Use when Claude Code should use specified tools without asking during invocation.
# argument-hint: "[argument]" # Use when autocomplete should show the arguments users can pass in Claude Code.
metadata:
  version: "1.0.0"
  # author: "<author name>" # Use when the skill has a known author to credit.
  # homepage: "<project URL>" # Use when the skill has a project page.
  # source: "<pinned upstream URL>" # Use when importing a skill from upstream.
  # shape: playbook # Use playbook for a numbered procedure or router for an entry that routes requests.
---
```

Match `name` to the skill directory. Describe what the skill does and when
to use it. Dotai shows `compatibility` under Requirements in the skill README
and uses `metadata.shape` to select the procedure checks.
