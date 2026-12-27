# Commit

**Agent:** you

**What it does:** Prepare the summary and the commit messages. **Gate 2.** Then commit.

**Gate 2, at Commit, at each tier.** Show these, and commit only after the user confirms:

1. The summary of the change and the commit messages, one commit for each logical change, in the format of the repository.
2. The pull request guidance: the base branch that the repository instructions name, a draft title and body in the format of the repository, and the statement that no pull request opens until the user asks.
3. The coverage before and after, if the project was below 80 percent before the run. The user decides.
4. The review findings that are open and not blocking. The user decides each one.

If the user wants a change at Gate 2, go back to Build and give the change to the `builder`. Then Verify and Review run again, and Gate 2 comes again.

**Leaves:** the commits.
