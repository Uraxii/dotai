# Write the body

**Agent:** you

**What it does:** Write it from the full diff, for a reviewer who has one minute. Use the template of the repository. If there is none, use these sections:

- **Summary:** what changes for the user of the code, and why.
- **Evidence:** the behavior before and after, with the check that shows it.
- **Risk:** what it can break, and how to go back.

Leave out logs, local paths, links to `.ai/`, secrets, and personal data.

**Leaves:** the body. Save the text as `pull-request-body.txt` in the run directory.
