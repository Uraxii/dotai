# Phase P prototype of the PowerShell hook primitives (hook-primitives.md).
# Syntax stays inside Windows PowerShell 5.1: no ternary, no ??, no
# ConvertFrom-Json -AsHashtable or -Depth, ASCII only.
Set-StrictMode -Version 2.0

$script:HarnessData = $null

function Get-HookHarnessData {
    param([Parameter(Mandatory)][string]$Harness)
    if ($null -eq $script:HarnessData) {
        # The generator copies this module and harness-data.json into hooks/lib/ (D5, D8).
        $path = Join-Path $PSScriptRoot 'harness-data.json'
        $script:HarnessData = [System.IO.File]::ReadAllText($path, [System.Text.Encoding]::UTF8) | ConvertFrom-Json
    }
    $entry = $script:HarnessData.PSObject.Properties[$Harness]
    if ($null -eq $entry) { throw "unknown harness '$Harness'" }
    return $entry.Value
}

function Get-HookMember {
    param($Object, [string]$Name)
    if ($null -eq $Object -or $Object -is [string]) { return $null }
    $property = $Object.PSObject.Properties[$Name]
    if ($null -eq $property) { return $null }
    return $property.Value
}

# Paths an apply_patch body names (Codex tool_input.command, Copilot toolArgs).
function Get-PatchPaths {
    param([string]$Patch)
    $paths = @()
    foreach ($line in ($Patch -split "`n")) {
        if ($line -match '^\*\*\* (Add|Update|Delete) File: (.+?)\r?$') { $paths += $Matches[2] }
        elseif ($line -match '^\*\*\* Move to: (.+?)\r?$') { $paths += $Matches[1] }
    }
    return ,$paths
}

function Read-HookInput {
    param([Parameter(Mandatory)][string]$Harness, [string]$Text)
    if (-not $PSBoundParameters.ContainsKey('Text')) { $Text = [Console]::In.ReadToEnd() }
    $raw = $Text | ConvertFrom-Json
    $toolName = Get-HookMember $raw 'tool_name'
    $toolInput = Get-HookMember $raw 'tool_input'
    if ($null -eq $toolName) {
        # Copilot native format: toolName and toolArgs, toolArgs maybe a JSON string.
        $toolName = Get-HookMember $raw 'toolName'
        $toolInput = Get-HookMember $raw 'toolArgs'
        if ($toolInput -is [string] -and $toolInput.TrimStart().StartsWith('{')) { $toolInput = $toolInput | ConvertFrom-Json }
    }
    $paths = @()
    if ($toolInput -is [string]) {
        $paths = Get-PatchPaths $toolInput
    } else {
        foreach ($name in @('file_path', 'path')) {
            $value = Get-HookMember $toolInput $name
            if ($value) { $paths = @($value); break }
        }
        $command = Get-HookMember $toolInput 'command'
        if ($paths.Count -eq 0 -and $toolName -eq 'apply_patch' -and $command) { $paths = Get-PatchPaths $command }
    }
    $command = $null
    if ($toolName -ne 'apply_patch' -and $toolInput -isnot [string]) { $command = Get-HookMember $toolInput 'command' }
    $transcript = Get-HookMember $raw 'transcript_path'
    if ($null -eq $transcript) { $transcript = Get-HookMember $raw 'transcriptPath' }
    $range = $null
    foreach ($name in @('offset', 'limit', 'view_range')) {
        if ($null -ne (Get-HookMember $toolInput $name)) { $range = $name }
    }
    return [pscustomobject]@{
        Harness        = $Harness
        ToolName       = $toolName
        FilePaths      = $paths
        Command        = $command
        Ranged         = ($null -ne $range)
        Prompt         = (Get-HookMember $raw 'prompt')
        TranscriptPath = $transcript
        Source         = (Get-HookMember $raw 'source')
        Cwd            = (Get-HookMember $raw 'cwd')
        AgentId        = (Get-HookMember $raw 'agent_id')
        Raw            = $raw
    }
}

function Set-DottedValue {
    param([System.Collections.IDictionary]$Document, [string]$Dotted, $Value)
    $node = $Document
    $parts = $Dotted.Split('.')
    for ($i = 0; $i -lt $parts.Length - 1; $i++) {
        if (-not $node.Contains($parts[$i])) { $node[$parts[$i]] = [ordered]@{} }
        $node = $node[$parts[$i]]
    }
    $node[$parts[$parts.Length - 1]] = $Value
}

function Write-Envelope {
    param([string]$Harness, [string]$Kind, [string]$EventName, [string]$Text)
    $envelope = Get-HookMember (Get-HookHarnessData $Harness).envelopes $Kind
    if ($null -eq $envelope) { return }
    $document = [ordered]@{}
    $with = Get-HookMember $envelope 'with'
    if ($null -ne $with) {
        foreach ($property in $with.PSObject.Properties) {
            $value = $property.Value
            if ($value -eq '<event>') { $value = $EventName }
            Set-DottedValue $document $property.Name $value
        }
    }
    Set-DottedValue $document $envelope.path $Text
    [Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)
    [Console]::Out.Write(($document | ConvertTo-Json -Compress -Depth 10) + "`n")
}

function Write-HookContext {
    param([Parameter(Mandatory)][string]$Harness, [Parameter(Mandatory)][string]$EventName, [Parameter(Mandatory)][string]$Text)
    Write-Envelope -Harness $Harness -Kind 'context' -EventName $EventName -Text $Text
}

function Write-HookDeny {
    param([Parameter(Mandatory)][string]$Harness, [Parameter(Mandatory)][string]$Reason)
    Write-Envelope -Harness $Harness -Kind 'deny' -EventName 'PreToolUse' -Text $Reason
}

function Write-HookNotice {
    param([Parameter(Mandatory)][string]$Harness, [Parameter(Mandatory)][string]$Text)
    Write-Envelope -Harness $Harness -Kind 'notice' -EventName '' -Text $Text
}

# Lexical: resolve . and .. without touching disk, on / separators.
function Resolve-LexicalPath {
    param([string]$Path)
    $out = New-Object System.Collections.Generic.List[string]
    foreach ($part in $Path.Split('/')) {
        if ($part -eq '' -or $part -eq '.') { continue }
        if ($part -eq '..') { if ($out.Count -gt 0) { $out.RemoveAt($out.Count - 1) } ; continue }
        $out.Add($part)
    }
    $joined = [string]::Join('/', $out.ToArray())
    if ($Path -match '^[A-Za-z]:/') { return $joined }
    return '/' + $joined
}

# True only if Path, resolved against Cwd, is inside <git top>/.ai/.
# Mirrors in_project_allowed in steer's block_markdown_edits.sh.
function Test-HookScratchPath {
    param([Parameter(Mandatory)][string]$Path, [string]$Cwd, [string]$ProjectDir)
    $path = $Path.Replace('\', '/')
    if (-not ($path.StartsWith('/') -or $path -match '^[A-Za-z]:/')) {
        if (-not $Cwd) { return $false }
        $path = $Cwd.Replace('\', '/') + '/' + $path
    }
    $path = Resolve-LexicalPath $path
    $item = Get-Item -LiteralPath $path -Force -ErrorAction SilentlyContinue
    if ($null -ne $item -and $item.LinkType) { return $false }
    $dir = $path
    $rest = ''
    while (-not (Test-Path -LiteralPath $dir -PathType Container)) {
        $cut = $dir.LastIndexOf('/')
        if ($cut -lt 0) { return $false }
        $rest = $dir.Substring($cut) + $rest
        $dir = $dir.Substring(0, $cut)
        if ($dir -eq '') { $dir = '/' }
    }
    $prefix = & git -C $dir rev-parse --show-prefix 2>$null
    if ($LASTEXITCODE -eq 0) {
        $rel = [string]$prefix + $rest.TrimStart('/')
    } else {
        $root = $ProjectDir
        if (-not $root) { $root = $Cwd }
        if (-not $root) { return $false }
        $root = (Resolve-LexicalPath $root.Replace('\', '/')).TrimEnd('/')
        if (-not $path.StartsWith($root + '/')) { return $false }
        $rel = $path.Substring($root.Length + 1)
    }
    return $rel.StartsWith('.ai/')
}

Export-ModuleMember -Function Get-HookHarnessData, Read-HookInput, Write-HookContext, Write-HookDeny, Write-HookNotice, Test-HookScratchPath, Resolve-LexicalPath
