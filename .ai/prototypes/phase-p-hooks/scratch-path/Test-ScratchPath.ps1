# X4 option B launcher: Test-HookScratchPath from HookIO.psm1. Exit 0 = inside.
param([Parameter(Mandatory)][string]$File, [Parameter(Mandatory)][string]$Cwd)
Import-Module (Join-Path $PSScriptRoot '../primitives/HookIO.psm1')
if (Test-HookScratchPath -Path $File -Cwd $Cwd -ProjectDir $env:CLAUDE_PROJECT_DIR) { exit 0 }
exit 1
