# Devin Cloud

Devin Cloud does not load the `agents/*.md` profiles of a plugin. It has neither `todo_write` nor `run_subagent`.

- Task list: `task_create`, `task_update`, and `task_list`.
- Start an agent: a child session (`devin_session_create`, then `devin_session_interact` with `notify_on_response=true`), or a shared-VM workflow (`run_workflow` with `vm_mode="shared"`).
- In the brief of each stage agent, tell it to read `<plugin directory>/agents/<name>.md` and follow it. Then give the brief of the stage. The plugin directory is `../..` from the directory of this skill.
- Also give the skills directory in each brief: the full path of `..` from the directory of this skill.
- Tell each stage agent that it is a stage agent that runs a brief. Then it ignores `rules/zakia.md` and `pipeline`.
- A child session runs on a separate VM, unless you use `vm_mode="shared"`. Tell each stage that changes files, for example `builder`, to commit to the branch of the run and push it before it ends, so that you and the later stages can read the commits. In Devin Cloud, this replaces the rule "make no commit and no push" of the agent file. Gate 2 then approves the merge or the pull request, not the first commit.
- A separate VM cannot read the run directory. Put the text of earlier outputs in the brief, not their paths. Tell the stage to return its evidence in its reply.
