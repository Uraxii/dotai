# Author a skill

The result is a skill, an agent file, or a workflow file. The reader of that file is an agent, so the work is done when an agent can find the file and follow it.

1. **Explore**, `explorer`: find the files that already cover the subject, the conventions of the files next to it, and each file that names it.
2. **Criteria**, user: agree when an agent must load the file, what the file must achieve, and which scripts it needs. *Standard, large.* At the smaller tiers, only when a decision is open.
3. **Build the scripts**, `programmer`: write the scripts and their tests, a failing test first. Only if the file needs new or changed scripts.
4. **Write**, `skill-writer`: write the text, with the real commands of the scripts. Write the README too, unless a generator makes it. The step is done when the lint of each file has no FAIL.
5. **Verify**, `verifier`: run the lints, the checks of the repository, the tests of the scripts, and each safe command that the text names. Make sure that each file that the text names exists, that the frontmatter has a `name` and a `description`, and that the name of a skill is the name of its directory. Add `principle-write-a-skill`, and `principle-write-a-readme` if a README changed, for their lints.
6. **Review**, `reviewer`: review the text against the criteria and the conventions of the repository. Add `principle-write-a-skill`, and `principle-write-a-readme` if a README changed.
7. **Security review**, `security-reviewer`: review the change for security. Only with a security trigger.
8. **Approve the commit**, user.

If the structure is an open choice, for example one skill or several, add Design, Challenge the design, and Approve the design from `add-feature` after Criteria.

If a script fails, go back to Build the scripts. If the text fails, go back to Write. If Write reports a missing script, do Build the scripts, then Write again. That is not a failure.

**Result:** the files, the lint output with no FAIL, and the review findings.
