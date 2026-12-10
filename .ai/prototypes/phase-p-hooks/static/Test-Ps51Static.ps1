# Static ps-5.1 checks (tests.md 10, row 5): PSScriptAnalyzer compatibility
# rules for Windows PowerShell 5.1, plus ASCII-only. Usage:
#   pwsh -File Test-Ps51Static.ps1 -ModulePath <dir with PSScriptAnalyzer> -Path <file>...
param([Parameter(Mandatory)][string]$ModulePath, [Parameter(Mandatory)][string[]]$Path)
$ErrorActionPreference = 'Stop'
# -File passes a comma list as one string.
$Path = @($Path | ForEach-Object { $_ -split ',' })
$env:PSModulePath = $ModulePath + [System.IO.Path]::PathSeparator + $env:PSModulePath
Import-Module PSScriptAnalyzer
$target = 'win-8_x64_10.0.17763.0_5.1.17763.316_x64_4.0.30319.42000_framework'
$settings = @{
    IncludeRules = @('PSUseCompatibleSyntax', 'PSUseCompatibleCommands', 'PSUseCompatibleTypes')
    Rules = @{
        PSUseCompatibleSyntax   = @{ Enable = $true; TargetVersions = @('5.1') }
        PSUseCompatibleCommands = @{ Enable = $true; TargetProfiles = @($target) }
        PSUseCompatibleTypes    = @{ Enable = $true; TargetProfiles = @($target) }
    }
}
$total = 0
foreach ($file in $Path) {
    $findings = @(Invoke-ScriptAnalyzer -Path $file -Settings $settings)
    $bytes = [System.IO.File]::ReadAllBytes($file)
    $nonAscii = @($bytes | Where-Object { $_ -gt 127 }).Count
    '{0}: {1} compatibility findings, {2} non-ASCII bytes' -f (Split-Path -Leaf $file), $findings.Count, $nonAscii
    foreach ($finding in $findings) { '  line {0} {1}: {2}' -f $finding.Line, $finding.RuleName, $finding.Message }
    $total += $findings.Count + $nonAscii
}
"TOTAL $total"
