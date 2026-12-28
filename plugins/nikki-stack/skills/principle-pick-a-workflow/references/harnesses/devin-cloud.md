# Devin Cloud

Devin Cloud does not load the `agents/*.md` profiles of a plugin. It has neither `todo_write` nor `run_subagent`.

- Task list: `task_create`, `task_update`, and `task_list`.
- Start an agent: a child session (`devin_session_create`, then `devin_session_interact` with `notify_on_response=true`), or a shared-VM workflow (`run_workflow` with `vm_mode="shared"`).
- In the brief of a child session, tell it to read `<plugin directory>/agents/<name>.md` and follow it. Then give the brief of the stage. The plugin directory is `../..` from the directory of this skill.
- Also give the skills directory in each brief: the full path of `..` from the directory of this skill.
- Tell the child session that it is a stage agent that runs a brief. Then it ignores `rules/zakia.md` and `pipeline`.
- A child session runs on a separate VM, unless you use `vm_mode="shared"`. Tell each stage that changes files, for example `builder`, to push its branch before it ends, so that you and the later stages can read the commits.
