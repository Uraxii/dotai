# Prepare the branch

**Agent:** you

**What it does:**

1. Take the base branch from the repository instructions, and run `git fetch origin <base>`.
2. Read the full diff: `git diff origin/<base>...HEAD`. If it has something that does not belong to the change, stop and tell the user.
3. Push: `git push -u origin <branch>`. If the remote rejects the push, tell the user. Do not force it.

**Leaves:** the pushed branch.
