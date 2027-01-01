# Approved changes to output-architect.md

This file wins where it differs from 03-architect/output-architect.md.

1. **Direct text, no pointer.** No `references/<language>.md`, no generator function for it, no pointer, no proof of a read, no count of 3 calls. The rules stay as individual files in `guidelines/`. On the first touch of a language, the hook puts the text of all enabled rules of that language into the context.
2. **State for each agent:** which languages were sent, and which wait because they did not fit below 9000 characters. Waiting languages come after the next tool call of any tool, also when that call touches no code. `compact` and `clear` reset it. With no session ID, keep no state and send at each touch. A rule that belongs to more than one language need not come two times.
3. **Advice only.** Each broken rule gives `context`, never `deny`, also for the 5 rules with enforcement `block`, in all harnesses and for all tools. The message does not say "before other work". After a shell command it says: these uncommitted lines break the rule; correct the ones that you wrote, and report the others.
4. **Written files:** `since` is the start time of this shell call, which a `pre-tool` run records, keyed by a hash of the tool input (as `hooks/logic/tool-loop-and-scope.mjs`). No guess of 60 seconds. If there is no record, check no file (the rules are still sent). Remove a record after its use.
5. **No replacement of shell variables** in the search of the command text. Keep the change of `.{ts,tsx}`. Keep a test for a file name in a variable.
6. **`gd.comment.no-body-comments`:** in the rule text, replace the search line with "A line that starts with `#@` is code, not a comment."
7. The field `response` in the adapters stays, only for the search of results (`git diff`, `grep -rn`).
8. No rules at session start. Git check after each shell command: yes, with the security limits of the design.

Criteria: decisions.md, section "Decision on the approach". Criterion 3 now means: each agent gets the text of each rule one time.
