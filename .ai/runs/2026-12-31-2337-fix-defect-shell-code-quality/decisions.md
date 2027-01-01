# Decisions

- When the rules come (user, 2026-12-31): each time an agent touches, edits, or creates a file of a language with rules. Liberal: a false positive is acceptable, a false negative is not. This replaces the option to send the rules only when an agent starts.
- The user suggests an instruction for agents not to edit files with particular tools (the shell).
- Open: block or advice for a rule that a written file breaks. Earlier (2026-12-30), the user said: "this is not a gate. This is an advisory."
- Open: which rules get a check after a write.
- No path check (user, 2026-12-31): "And we certainly shouldn't be checking the path, the file. It should just be the file types and anything else that would identify a particular type of file." So the location of a file does not matter: the check for the project root and the list EXCLUDED_PATH go away. The type of the file decides: extension, file name, shebang, and similar. This replaces point 3 of "Done when" in the handoff (no rules for /usr, node_modules, the plugin directory).

## Challenge items, waiting for the user

1. A shell command can change a code file and not name it. Promise only what the text shows, or also look at git?
2. The checks after a write start linters from the folder of the file (node_modules/.bin, .venv). Keep the root check only for them?
3. A failed command gives no rules now. Also use the failure events?
4. Rules over the 9000 limit can stay unsent. Send them after the next call?
5. "Each time" or one time for each agent?

User, in reply to the five items and the criteria: "look at how ox vibesec hook does." The findings are in ox-vibesec-comparison.md. The five items are still open.

## Decision on the approach

User, 2027-01-01, in reply to the comparison and a changed recommendation: "Do what ox does. It is a better approach."

Read as: follow the approach of OX also where the main session recommended against it (the rules in a file with an instruction to read it, and the languages of the project at session start). The earlier, more specific decisions stay where OX differs: no check of the location of a file (OX leaves out scratch paths), and no false negatives (the OX parser can miss a file; a wider search is permitted).

Criteria, shown to the user two times with no objection, and not confirmed word for word. The user sees them again with the design:

1. An agent that reads, changes, or creates a code file gets the rules of that language, with the file tools or the shell, also when the command fails.
2. The location of the file makes no difference. A known file type does.
3. Each agent gets each rule one time (again after a compaction or a clear), and no rule stays unsent while the agent works.
4. A comment in a GDScript function body gives a correction with the line number, as advice. Lines that start with `#@` do not.
5. The agents that write code are told to edit code files with the file tools. The reviewers are told to check the rules.
6. Points 1 to 4 work in all four harnesses, as far as each harness permits. New tests prove this and fail on the present version.

Linters of a project (eslint, .venv Python) start only for a file in the project, as now (security).

Waiting for the user: approval of the design with the 4 items of the critic, and 3 choices (languages at session start, Git check, text of gd.comment.no-body-comments).

## The user rejects the pointer and the combined files

User: "No, I want individual guidence files. can we just inject the correct guidence into the context?"

Result for the design (replaces these parts of output-architect.md):
- The rules stay as they are: one file for each rule in guidelines/. No generated references/<language>.md, no generator change.
- On the first touch of a language, the hook puts the text of the rules of that language directly into the context. No pointer, no proof of a read, no count of 3 calls.
- State for each agent: the languages that were sent. If a second language does not fit below 9000 characters, it comes after the next tool call.
- SKILL.md does not name a references/ file.
Everything else in the design stays. Still open: approval, the 4 items of the critic, and the choices on the Git check and the rule text. The choice on session start is still open too.

## Design approved

User, 2027-01-01: "yes, start the build." This approves the changed design (rules injected directly, individual files), the 4 corrections of the critic, and: no rules at session start; Git check after each shell command: yes; correct the `#@` line in gd.comment.no-body-comments: yes. Commit and push need a new approval.

User, 2027-01-01, during the build: "compare against the pstack code quality skill from dotai when done."

User, 2027-01-01, on the three parts from pstack: "yes, add those."
1. Run the detectors of all rules that a present runner can check (34 `warn` rules more: ruff, eslint, code_quality), as advice. The project's own linter settings stay in control.
2. Tell the agent when a check did not run because a tool is missing or failed. One time for each agent and tool, not at each edit.
3. A limit of 1 MB for a file that a check reads.
Not taken: the version check of the linter, combined reference files.
Order: after the correction of the defects A to E, before the next Verify, because both change the same files.

User, 2027-01-01: "stop using commands that get caught by the guard hook. blocks work." For this run, each brief says: delete no folders, leave temporary files in /dev/shm, use a new folder for each test, use no Git command that discards changes. A step that truly needs one is left out and reported.

User, 2027-01-01, after Verify 3: "yes check the entire line. do that one fix and then accept the other 2 for now. Lets just get to a stable state and get the update pushed." So: correct G1 only. G2 and G3 are accepted limits for now. After Review and Security review with no blocking finding: commit and push the branch claude/shell-code-quality-rules. No pull request was requested.

User, 2027-01-01: "no more security reviews. just fix this and continue."

User, 2027-01-01: "no more reviews." After the G1 correction: repository checks, commit, push.

Pushed on 2027-01-01: claude/shell-code-quality-rules. The hook guide change is on the local branch claude/hook-guide-shell-rules, on top of it.

Pull request 292 merged into develop by the user. Release pull request 293 (develop into main) is open.

User, 2027-01-01, on the code of 0.5.0: "WHY ARE THERE COMMENTS????? that was literally a code smell!!!!!"

User, 2027-01-01: "NO COMMENTS PERIOD! pstack did not allow comments. Why are they getting through now? next session investigates."
