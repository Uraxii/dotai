# Phase P port of shunt's check-file-size. Same arguments, same deny text.
$ErrorActionPreference = 'Stop'
Import-Module (Join-Path $PSScriptRoot 'lib/HookIO.psm1')

$minLines = 350
if ($env:SHUNT_MIN_LINES -match '^[0-9]+$') { $minLines = [int]$env:SHUNT_MIN_LINES }
$harness = 'claude'
if ($args.Count -ge 2 -and $args[0] -eq '--harness') { $harness = [string]$args[1] }
if (@('claude', 'codex', 'copilot', 'devin') -notcontains $harness) { exit 0 }

$hook = Read-HookInput -Harness $harness
if ($hook.Ranged -or $hook.FilePaths.Count -eq 0) { exit 0 }
$file = [string]$hook.FilePaths[0]
$cwd = $hook.Cwd
if (-not $cwd -and $harness -eq 'devin') { $cwd = $env:DEVIN_PROJECT_DIR; if (-not $cwd) { $cwd = (Get-Location).Path } }
if ($cwd -and -not ($file.StartsWith('/') -or $file -match '^[A-Za-z]:[/\\]')) { $file = "$cwd/$file" }
$slashed = '/' + $file.Replace('\', '/')
if ($slashed -notlike '*/../*' -and ($slashed -like '*/.handoffs/*' -or $slashed -like '*/handoffs/*')) { exit 0 }
if (-not (Test-Path -LiteralPath $file -PathType Leaf)) { exit 0 }

# wc -l counts newline bytes.
$lines = 0
foreach ($byte in [System.IO.File]::ReadAllBytes($file)) { if ($byte -eq 10) { $lines++ } }
if ($lines -le $minLines) { exit 0 }

$reason = "Delegate via the bulk-reader skill for understanding or questions about this $lines-line file, including answers with line citations. Keep the file out of the main agent's context; the reader returns the citations. If you are already the reader subagent, do not delegate again. Use main-agent chunks only for edits, explicit requests for exact content, or when no subagent tool exists. For those cases or subagent reads:"
if ($harness -eq 'claude' -and $hook.AgentId) { $reason = "You are the reader subagent; do not delegate again. File is $lines lines." }
$reason += " Read it in chunks of at most $minLines lines until you have read the full file."
switch ($harness) {
    'claude' { $reason += " Use Read with offset and limit (start with offset=1, limit=$minLines, then advance offset by $minLines)." }
    'devin' { $reason += " Use read with offset and limit (start with offset=1, limit=$minLines, then advance offset by $minLines)." }
    'copilot' { $reason += " Use view with view_range [start, end] (inclusive; start with [1, $minLines], then continue at $($minLines + 1))." }
}
$reason += " Or use bash: sed -n 'START,ENDp' FILE, with END-START+1 <= $minLines. Use grep for targeted lookups."
Write-HookDeny -Harness $harness -Reason $reason
exit 0
