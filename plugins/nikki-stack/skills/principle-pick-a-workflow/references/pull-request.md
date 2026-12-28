# Pull request

Open a pull request that is ready for review, and follow its checks and comments. Run this workflow only when the user asks for it. The user merges.

If the change is not committed yet, this workflow is not correct. Finish the run that made the change, with its Gate 2.

## Stages

Copy the stage names to the task list.

1. [Prepare the branch](stages/prepare-the-branch.md)
2. [Write the body](stages/write-the-body.md)
3. [Open](stages/open.md)
4. [Follow checks and comments](stages/follow-checks-and-comments.md)

You do all stages. The `builder` makes the corrections in stage 4. If the pull request is already open, skip stages 1 to 3.

The commands use the GitHub CLI. If it is not available, use the GitHub tool of the harness.

## Result

The link to the open pull request, the state of its checks and comments, and what the user must decide.
