param(
    [Parameter(Mandatory = $true)][string]$Game,
    [Parameter(Mandatory = $true)][string]$Name
)

$vortexRoot = Join-Path $env:APPDATA 'Vortex'
$downloadsDir = Join-Path (Join-Path $vortexRoot 'downloads') $Game
$stagingDir = Join-Path (Join-Path $vortexRoot $Game) 'mods'

function Get-ChildrenSafe([string]$Path, [switch]$Directory, [switch]$File) {
    if (Test-Path -LiteralPath $Path -PathType Container) {
        Get-ChildItem -LiteralPath $Path -Directory:$Directory -File:$File
    }
}

function Get-OccurrenceCount([string]$Text, [string]$Needle) {
    $count = 0
    $index = 0
    while (($index = $Text.IndexOf($Needle, $index, [StringComparison]::Ordinal)) -ge 0) {
        $count++
        $index += $Needle.Length
    }
    $count
}

$hasDownloads = Test-Path -LiteralPath $downloadsDir -PathType Container
$hasStaging = Test-Path -LiteralPath $stagingDir -PathType Container
"Vortex game ID: $Game   Pattern: $Name"
"Downloads: $downloadsDir $(if (-not $hasDownloads) { '(missing)' })"
"Staging:   $stagingDir $(if (-not $hasStaging) { '(missing)' })"
if (-not $hasDownloads -and -not $hasStaging) {
    "No default Vortex folders for '$Game'. Check the Vortex game ID and folder paths in Vortex."
    exit 1
}

$allArchives = Get-ChildrenSafe $downloadsDir -File
$allStaging = Get-ChildrenSafe $stagingDir -Directory
$manifests = @(Get-ChildrenSafe $stagingDir -File | Where-Object {
    $_.Name -like 'vortex.deployment*.json' -or $_.Name -like 'vortex.deployment*.msgpack'
})
"Manifests in staging folder: $($manifests.Count)"

$manifestText = @{}
foreach ($manifest in $manifests) {
    try {
        $manifestText[$manifest.Name] = [IO.File]::ReadAllText($manifest.FullName, [Text.Encoding]::UTF8)
    } catch {
        $manifestText[$manifest.Name] = $null
    }
}

$mods = [ordered]@{}
foreach ($folder in $allStaging | Where-Object { $_.Name -like $Name }) {
    $mods[$folder.Name] = $folder
}
foreach ($archive in $allArchives) {
    $key = [IO.Path]::GetFileNameWithoutExtension($archive.Name)
    if (($key -like $Name -or $archive.Name -like $Name) -and -not $mods.Contains($key)) {
        $mods[$key] = $null
    }
}
if ($mods.Count -eq 0) {
    "No mod matching '$Name' in the default downloads or staging folders."
    exit 1
}

foreach ($key in $mods.Keys) {
    ""
    "=== $key"
    $archives = @($allArchives | Where-Object { [IO.Path]::GetFileNameWithoutExtension($_.Name) -eq $key })
    if ($archives.Count -eq 0) { "  Download: none" }
    foreach ($archive in $archives) {
        "  Download: {0}  {1:N0} bytes ({2:N1} MB)  {3:yyyy-MM-dd HH:mm}" -f $archive.Name, $archive.Length, ($archive.Length / 1e6), $archive.LastWriteTime
    }

    $staging = $mods[$key]
    if (-not $staging) {
        "  Staging: no matching folder"
        continue
    }
    $fileCount = @(Get-ChildItem -LiteralPath $staging.FullName -File -Recurse -Force).Count
    "  Staging: yes ($fileCount files)"
    foreach ($manifest in $manifests) {
        $manifestContent = $manifestText[$manifest.Name]
        if ($null -eq $manifestContent) {
            "  Manifest $($manifest.Name): unreadable"
            continue
        }
        $matchCount = Get-OccurrenceCount $manifestContent $staging.Name
        "  Manifest $($manifest.Name): $matchCount text matches"
    }
}
