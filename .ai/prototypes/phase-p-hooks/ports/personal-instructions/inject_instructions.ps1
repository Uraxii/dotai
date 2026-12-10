# Phase P port of inject_instructions.sh. Same arguments, same output.
$ErrorActionPreference = 'Stop'
Import-Module (Join-Path $PSScriptRoot 'lib/HookIO.psm1')

function Fail([string]$Message) {
    [Console]::Error.WriteLine("inject_instructions: $Message")
    exit 0
}

$harness = $null
$eventName = 'SessionStart'
$file = 'instructions.md'
for ($i = 0; $i -lt $args.Count; $i += 2) {
    if ($i + 1 -ge $args.Count) { Fail "error: argument $($args[$i]): expected one argument" }
    $value = [string]$args[$i + 1]
    switch -CaseSensitive ($args[$i]) {
        '--harness' { if (@('claude', 'codex', 'copilot') -ccontains $value) { $harness = $value } else { Fail "error: argument --harness: invalid choice: '$value'" } }
        '--event' { if (@('SessionStart', 'SubagentStart') -ccontains $value) { $eventName = $value } else { Fail "error: argument --event: invalid choice: '$value'" } }
        '--file' { if (@('instructions.md', 'main-agent-instructions.md') -ccontains $value) { $file = $value } else { Fail "error: argument --file: invalid choice: '$value'" } }
        default { Fail "error: unrecognized arguments: $($args[$i])" }
    }
}
if (-not $harness) { Fail 'error: the following arguments are required: --harness' }

$path = Join-Path (Split-Path -Parent $PSScriptRoot) $file
if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { exit 0 }
try {
    $strict = New-Object System.Text.UTF8Encoding($false, $true)
    $text = $strict.GetString([System.IO.File]::ReadAllBytes($path))
} catch [System.Text.DecoderFallbackException] {
    Fail "UnicodeDecodeError: $path is not valid UTF-8"
} catch {
    Fail "cannot read $path"
}
$text = $text.Replace("`r`n", "`n").Replace("`r", "`n").Trim(" `t`n`f`v".ToCharArray())
if ($text -eq '') { exit 0 }
if ($harness -eq 'claude' -and $eventName -eq 'SessionStart') {
    [Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)
    [Console]::Out.Write($text + "`n")
    exit 0
}
Write-HookContext -Harness $harness -EventName $eventName -Text $text
exit 0
