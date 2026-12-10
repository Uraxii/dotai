# Plan: harness-portable skills, and hooks in bash and PowerShell

## 9. Primitives

| Bash (`hook-io.sh`) | PowerShell (`HookIO.psm1`) | Job |
|---|---|---|
| `hook_read_input` | `Read-HookInput` | Read stdin once. Return `tool_name`, `tool_input.file_path`, `prompt`, `transcript_path`, `source`. |
| `hook_harness_data` | `Get-HookHarnessData` | Read `lib/harness-data.json` for the harness in `$1`. |
| `hook_config_home` | `Get-HookConfigHome` | Config home for the harness. |
| `hook_plugin_root` | `Get-HookPluginRoot` | Plugin root from the harness variable. |
| `hook_emit_context` | `Write-HookContext` | Context envelope for harness and event. |
| `hook_deny` | `Write-HookDeny` | Deny envelope with a reason. |
| `hook_notice` | `Write-HookNotice` | System message the user sees. |
| `hook_in_project_scratch` | `Test-HookScratchPath` | True only if the resolved path is inside `<git top>/.ai/`. |

`hook_in_project_scratch` is the only primitive that resolves user-supplied paths. It resolves the full path, then checks the base. Hooks must not join or compare paths by hand.

Back to [index](README.md).
