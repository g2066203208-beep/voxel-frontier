$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
if((Get-Location).Drive.Name -ne "D"){throw "Use D drive"}
$env:TEMP=$pwd.Path
$env:TMP=$pwd.Path
$env:TMPDIR=$pwd.Path
$env:HOME=$pwd.Path
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONPYCACHEPREFIX=Join-Path $pwd 'pycache'
if((Test-Path -LiteralPath 'viewer_native.json') -or (Test-Path -LiteralPath 'viewer_run.json')){throw 'Receipts already exist'}
$t=[DateTime]::UtcNow
$ErrorActionPreference='Continue'
& abaqus viewer noGUI=viewer_109.py 1> viewer.out 2> viewer.err
$code=$LASTEXITCODE
$ErrorActionPreference='Stop'
[PSCustomObject]@{startUtc=$t.ToString('o');endUtc=[DateTime]::UtcNow.ToString('o');exitCode=$code;nativeCommand='abaqus viewer noGUI=viewer_109.py'}|ConvertTo-Json|Set-Content -LiteralPath viewer_run.json -Encoding utf8
if($code -ne 0 -or (-not (Test-Path -LiteralPath 'viewer_native.json')) -or (-not (Select-String -LiteralPath 'abaqus.rpy' -SimpleMatch 'PASS_NATIVE_CONTACT 2' -Quiet))){throw 'Inspect Viewer replay'}
Write-Output "Viewer contact fields complete."
