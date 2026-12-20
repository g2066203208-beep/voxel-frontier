# Offline. All solver outputs are inputs. This script only runs the three Python postprocessors.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$ResearchRoot,
    [Parameter(Mandatory)][string]$RatedArchives,
    [Parameter(Mandatory)][string]$Archive,
    [Parameter(Mandatory)][string]$WindRoot,
    [Parameter(Mandatory)][string]$LargeRoot,
    [Parameter(Mandatory)][string]$Report,
    [string]$Tower = "",
    [ValidateSet("9.343881-NTM", "9.343881-1ETM", "19.20214-NTM", "19.20214-1ETM")]
    [string[]]$Cases = @("9.343881-NTM", "9.343881-1ETM", "19.20214-NTM", "19.20214-1ETM"),
    [switch]$BaselineOnly
)
$ErrorActionPreference = "Stop"
if ($BaselineOnly) { $Cases = @() }
if (-not $Tower) { $Tower = Join-Path $WindRoot 'sources/tower-drag/timeseries' }
$rom = Join-Path $ResearchRoot 'simplified-study/2026-12-03'
$combined = Join-Path $ResearchRoot 'manuscript-history/2026-12-18-original-advisor-response/time-domain/combined_cases.csv'
$npz = Join-Path $LargeRoot 'npz'
$signed = Join-Path $LargeRoot 'signed'
$files = @()
foreach ($c in $Cases) {
    $src = Join-Path $WindRoot "native-full-$c/case/DTU_10MW_RWT.outb"
    if (-not (Test-Path -LiteralPath $src -PathType Leaf)) { throw "OUTB missing at $src" }
    $files += (Join-Path $npz "native-full-$c.npz")
}
$oldTemp = $env:TEMP
$oldTmp = $env:TMP
$oldBytecode = $env:PYTHONDONTWRITEBYTECODE
try {
    $temporary = New-Item -ItemType Directory -Force -Path (Join-Path $LargeRoot 'tmp')
    $env:TEMP = $temporary.FullName
    $env:TMP = $temporary.FullName
    $env:PYTHONDONTWRITEBYTECODE = '1'
    python (Join-Path $PSScriptRoot 'transfer.py') --rom $rom --archive $Archive --rated $RatedArchives --tower $Tower --runs $WindRoot --out $npz --report $Report --extra @Cases
    if ($LASTEXITCODE -ne 0) { throw "Wind transfer verification failed" }
    python (Join-Path $PSScriptRoot 'bf8_pair.py') --rom $rom --archive $Archive --out $Report --signed-dir $signed --wind @files
    if ($LASTEXITCODE -ne 0) { throw "BF8 verification failed" }
    python (Join-Path $PSScriptRoot 'verify_pair.py') $Report $signed $combined
    if ($LASTEXITCODE -ne 0) { throw "Signed-history verification failed" }
} finally {
    $env:TEMP = $oldTemp
    $env:TMP = $oldTmp
    $env:PYTHONDONTWRITEBYTECODE = $oldBytecode
}
