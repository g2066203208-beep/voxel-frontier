$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
if((Get-Location).Drive.Name -ne "D"){throw "Use the project D: drive"}
$env:TEMP = $pwd.Path
$env:TMP = $pwd.Path
$env:TMPDIR = $pwd.Path
$env:HOME = $pwd.Path
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PYTHONPYCACHEPREFIX = (Join-Path $pwd 'pycache')
if((Test-Path -LiteralPath './stress_view.json') -or (Test-Path -LiteralPath '../operating_20261226/run.lck')){throw "Archive exists or ODB locked."}
$start=[DateTime]::UtcNow
$ErrorActionPreference='Continue'
& abaqus viewer noGUI=viewer_single.py 1> viewer.out 2> viewer.err
$status=$LASTEXITCODE
$ErrorActionPreference='Stop'
[PSCustomObject]@{startUtc=$start.ToString('o');endUtc=[DateTime]::UtcNow.ToString('o');exitCode=$status;nativeCommand='abaqus viewer noGUI=viewer_single.py'}|ConvertTo-Json|Set-Content -LiteralPath viewer_run.json -Encoding utf8
if($status -ne 0){throw "Viewer did not complete"}
if((-not (Test-Path -LiteralPath ./stress_view.json)) -or (-not (Select-String -LiteralPath './abaqus.rpy' -SimpleMatch 'PASS_NATIVE 7' -Quiet))){throw "Review replay"}
Write-Output "Viewer exported 7 fields."
