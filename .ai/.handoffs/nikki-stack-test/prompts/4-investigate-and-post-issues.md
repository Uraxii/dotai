# Investigate and post the feedback as issues

Investigate each FAIL in `results/notes.md`, and each other problem that you had
with the plugin. Then post the feedback as GitHub issues in `Uraxii/dotai`. No
bugs is a good result. Do not look for unusual cases that no user has.

## Rules

- Do not change the installed plugin, the settings of the harness, or a project
  outside this folder. On GitHub, only make issues and comments in
  `Uraxii/dotai`, as this file says. Make no branch and no pull request, and
  close no issue.
- Work on a copy: copy the plugin folder to `investigation/plugin-copy/`.
- If a live test needs a different plugin or a changed setting, ask the user
  first. Say what you change and how you put it back.
- **The repository is public.** Put no private data in an issue: no secrets, no
  email address, no user name, no full home path, and nothing from a different
  project. Write `~` for the home folder.

## For each problem

1. **Repeat it.** Find the shortest steps that show it. If it does not occur
   again, say how many times you tried.
2. **Find which part is wrong.** Follow the data in this order, and stop at the
   first part that is not correct:
   1. The harness starts the hook, or loads the skill or the agent. If no hook
      runs, first check if the harness must trust or enable plugin hooks.
   2. The matcher in `hooks/<harness>-hooks.json` has the real tool name.
   3. The input has the fields that the code reads. In the copy, add a line to
      `hooks/run-hook.mjs` that writes the raw input to a file. Compare a real
      input with `hooks/harness-adapters.mjs`.
   4. The logic in `hooks/logic/` gives the correct result for that input.
   5. The output has the form that the harness accepts.
   6. The harness shows the output to the agent or to the user.

   For a skill or an agent, compare what the text tells you to do with the tools
   that you really have. Read `skills/pipeline/references/harnesses/`.
3. **Prove the cause.** Change only that one thing in the copy and show that the
   result changes. You can run a hook by hand: give a saved input on stdin to
   `node hooks/run-hook.mjs <harness> <event> <hook ID>`. `<harness>` is
   `claude`, `codex`, `copilot`, or `devin`. If you cannot prove the cause, write
   "probable" and what is missing.
4. **Find the correct way in this harness.** Start from what the user must get,
   not from the present code. Read the official documentation for your version of
   the harness, and test what it says, because it can be wrong or old. If the
   harness cannot do it, say so with the evidence, and give the best fallback.
   The plugin must continue to support all four harnesses.
5. **Test the correction in the copy.** Say if you tested it live in the harness
   or only by hand. Run `node --test hooks/tests/*.test.mjs` in the copy, if the
   tests are there, so that the correction does not break a different harness.

Also answer the questions in "Questions to answer" in the file of your harness,
if you can answer them with a short test.

## Recommend guidelines

For each cause, ask: which rule would have prevented this, for the next feature
too? Read `skills/principle-write-a-skill/references/build-a-hook.md` and
`skills/pipeline/references/harnesses/` in the plugin first.

- If a rule there already covers it, name that rule and say why it did not help.
- A guideline covers a type of mistake in this harness, not only this one bug.
- Prefer a check that finds the mistake, such as a test with a real saved input,
  to a text that an agent must remember.
- Combine causes that need the same rule. No new guideline is a correct result.
- Only recommend. Do not write them in the plugin, in `AGENTS.md`, or in another
  rules file. The user decides.

## Post the issues

1. **Look for the same problem first.** Search the open and closed issues of
   `Uraxii/dotai`:

   ```
   gh issue list --repo Uraxii/dotai --state all --search "nikki-stack <words>"
   ```

   If an issue has the same cause, do not make a new one. Add a comment to it
   with your harness, your version, and only the new facts.
2. **Write a draft for each bug.** Copy `issue-bug.md` to
   `results/issue-<number>-<short-name>.md` and fill it. Use one issue for each
   cause, not for each symptom. The recommended guideline is part of the issue.
3. **Read each draft again** for private data, and check that a person who did
   not see this session can repeat the bug.
4. **Post each draft.** The body is the text below the first `---` line:

   ```
   gh issue create --repo Uraxii/dotai --label bug --title "<title>" --body-file <file with only the body>
   ```

   If you have no permission to add a label, leave the label out.
5. **Post one summary for this harness** from `issue-summary.md`, also if there
   are no bugs. Post it last, without a label, so that it can link the bugs.

**Do not post a security problem.** If an attacker could use it against a person
who has the plugin, keep it only in `results/` and tell the user.

**If you cannot post,** for example because `gh` is missing or not logged in, use
a different GitHub tool that you already have. If there is none, keep the drafts
in `results/`, and tell the user the title and the file of each one. Do not ask
for a password or a token.

At the end, show the user a link to each issue and comment, with its severity,
and say what you did not post. Keep the folder `investigation/`, and say that the
user can delete it.
