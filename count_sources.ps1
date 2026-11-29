# Counts Markdown source-link occurrences, not independent or verified sources.
param(
    [string]$MusicDir = (Join-Path $PSScriptRoot "music"),
    [switch]$AsJson
)
$ErrorActionPreference = "Stop"
if (-not (Test-Path -LiteralPath $MusicDir -PathType Container)) { throw "Not a directory: $MusicDir" }
$sourceCounts = @{}
$files = @(Get-ChildItem -LiteralPath $MusicDir -Filter "*.md" -File)
foreach ($f in $files) {
    $content = Get-Content -LiteralPath $f.FullName -Encoding UTF8 -Raw
    $inSource = $false
    $sections = 0
    $count = 0
    foreach ($line in ($content -split "`r?`n")) {
        if ($line.Trim() -eq "### 来源") { $inSource = $true; $sections++; continue }
        if ($inSource -and $line -match '^\s*#') { $inSource = $false }
        if ($inSource) { $count += [regex]::Matches($line, '\]\(https?://(?:[^()\s]|\([^()]*\))*\)').Count }
    }
    if ($sections -eq 0) { $key = "no source section" }
    elseif ($count -eq 0) { $key = "0 source links" }
    elseif ($count -eq 1) { $key = "1 source link" }
    elseif ($count -le 4) { $key = "$count source links" }
    elseif ($count -le 7) { $key = "5-7 source links" }
    else { $key = "8+ source links" }
    if (-not $sourceCounts.ContainsKey($key)) { $sourceCounts[$key] = 0 }
    $sourceCounts[$key]++
}
if ($AsJson) {
    @{files_scanned=$files.Count; counts=$sourceCounts; meaning="Source-link occurrences, not external fact verification"} | ConvertTo-Json -Depth 4
} else {
    $sourceCounts.Keys | Sort-Object | ForEach-Object { "${_}: $($sourceCounts[$_])" }
}
