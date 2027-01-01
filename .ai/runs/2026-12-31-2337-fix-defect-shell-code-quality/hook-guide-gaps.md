# Gaps in principle-write-a-skill for hooks

User, 2027-01-01: "yes, fix the hook guide and starter after this build". A separate change with its own commit, after Verify of the present build.

Files: skills/principle-write-a-skill/references/build-a-hook.md, hook-checks.md, assets/hook-starter/.

1. No test in a real harness. Add a last step: install the plugin in each harness, cause the hook to run, see its message. If a harness is not available, report "not tested".
2. The rule example does not see the shell (matchers and guidedFiles). Guide and starter.
3. No section on the limits of rule hooks: shell commands, files that a script writes, failed tool calls.
4. The starter skips files outside the project and EXCLUDED_PATH with no note. Guide and starter. Linters stay in the project (security).
5. No guide for the selection of tools: if a missed case is worse than an extra message, start after all tools.
6. correctNow always gives deny, a block in Claude Code and Codex. Add an advice form. Guide and starter.
7. No warning that a hook which checks files after a shell command can tell an agent to correct code of a different agent.
