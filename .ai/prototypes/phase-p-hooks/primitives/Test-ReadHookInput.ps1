# Read-HookInput against every committed phase 0 tool fixture. Prints one row
# per fixture: harness, fixture, ToolName, FilePaths, Command, Ranged.
param([Parameter(Mandatory)][string]$Repo)
$ErrorActionPreference = 'Stop'
Import-Module (Join-Path $PSScriptRoot 'HookIO.psm1')
$failures = 0
$expected = @{
    'claude/pre-tool-use.file-edit.write.json'      = '<scratch>/workspace/draft.txt'
    'claude/pre-tool-use.read.json'                 = '<scratch>/workspace/notes.txt'
    'codex/pre-tool-use.file-edit.json'             = 'notes.md'
    'copilot/pre-tool-use.file-edit.json'           = '<CWD>/small.txt'
    'copilot/pre-tool-use.file-edit.apply-patch.json' = 'small.txt'
    'copilot/pre-tool-use.read.json'                = '<CWD>/small.txt'
    'copilot/pre-tool-use.read.claude-format.json'  = '<CWD>/small.txt'
}
foreach ($harness in @('claude', 'codex', 'copilot')) {
    foreach ($file in Get-ChildItem -LiteralPath (Join-Path $Repo "harnesses/$harness/fixtures") -Filter 'pre-tool-use.*.json') {
        $key = "$harness/$($file.Name)"
        $hook = Read-HookInput -Harness $harness -Text ([System.IO.File]::ReadAllText($file.FullName))
        $paths = [string]::Join(',', [string[]]$hook.FilePaths)
        $verdict = 'n/a '
        if ($expected.ContainsKey($key)) {
            if ($paths -eq $expected[$key]) { $verdict = 'PASS' } else { $verdict = 'FAIL'; $failures++ }
        }
        '{0} {1,-50} tool={2,-12} paths={3,-32} command={4}' -f $verdict, $key, $hook.ToolName, $paths, $hook.Command
    }
}
"FAILURES $failures"
exit $failures
