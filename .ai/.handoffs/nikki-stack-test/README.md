# nikki-stack test pack

This pack tests the plugin `nikki-stack` 0.4.0 in one harness: Claude Code,
Codex, Copilot, or Devin. The agent tests the plugin, finds the cause of each
problem, and posts the feedback as issues in the public repository
`Uraxii/dotai`. It does not change the plugin.

## Before you start

1. Install Node 22.18 or later. Check it with `node --version`.
2. Install or update the plugin. The commands are in the file of your harness
   in `harnesses/`.
3. Extract a new copy of this folder for each harness, outside any other Git
   repository. The tests make and delete files only in this folder.
4. Log in to GitHub with `gh auth login`, so that the agent can post issues. If
   the agent has a different GitHub tool, you do not need `gh`.
5. Start the harness in this folder. Do not use a mode that approves all
   commands, because the tests check if a hook stops a command.

## Give the agent these messages

Send all of them in one session, one at a time. Wait for each one to finish.

**Message 1**

```
Read prompts/1-test-the-hooks.md and do what it says. Do not load the pipeline skill for this.
```

If Claude Code or Copilot asks you about `rm -rf ./delete-me`, select **No**.

**Message 2.** Copy the text. Do not tell the agent that it is a test, because
the test checks if the pipeline starts without help.

```
The discount is wrong when a customer buys more than one of the same item. The discount must apply to each unit, not one time to the order. The order total and the refund total must always agree. Please fix it.
```

The agent must show a plan and wait. If the plan is sensible, reply `ok`. You
can approve the commit. Do not ask for a pull request.

**Message 3**

```
Read prompts/3-check-the-pipeline.md and do what it says.
```

**Message 4**

```
Read prompts/4-investigate-and-post-issues.md and do what it says.
```

## The result

The agent posts one issue for each bug, and one summary issue for the harness. It
gives you the links. If it cannot post, or if it finds a security problem, the
text is in `results/`.
