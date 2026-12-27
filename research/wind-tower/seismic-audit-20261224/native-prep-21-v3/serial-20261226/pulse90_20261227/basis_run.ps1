param([ValidateSet('check','solve')][string]$Phase='check')
$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$env:TEMP="$pwd\scratch"
$env:TMP=$env:TEMP
$env:PYTHONDONTWRITEBYTECODE='1'
if($pwd.Drive.Name -ne 'D' -or (Test-Path ../PAUSE_EQ) -or (Get-FileHash run.inp).Hash -ne '6c491bf68b011303a195c90525c05c43e40b2718253e0348f1e6a054477450b6' -or (Get-Process standard -ErrorAction SilentlyContinue) -or ((Get-PSDrive D).Free -lt 3500MB)){throw 'capacity, input or pause'}
if((Test-Path run.odb) -or (Test-Path run.sta) -or (Test-Path solve.log)){throw 'existing production outputs'}
if($Phase -eq 'check'){
 if((Test-Path run_dc.dat) -or (Test-Path dc.log)){throw 'existing DC'}
 & abaqus job=run_dc input=run.inp datacheck cpus=4 memory=3200mb scratch="$env:TEMP" interactive *> dc.log
 if($LASTEXITCODE -ne 0){throw 'Data check exit'}
}
if(!(Select-String dc.log -Pattern 'Abaqus JOB run_dc COMPLETED' -Quiet) -or !(Select-String run_dc.dat -Pattern 'ANALYSIS DATACHECK COMPLETE' -Quiet) -or (Select-String run_dc.dat,run_dc.msg -Pattern '^\s*\*\*\*ERROR' -Quiet)){throw 'DC review'}
$w=@(Select-String run_dc.dat -Pattern '^\s*\*\*\*WARNING:'|ForEach-Object Line)
$baseline=@(Select-String ../stage1_20261226/run_dc.dat -Pattern '^\s*\*\*\*WARNING:'|ForEach-Object Line)
if($w.Count -ne 13 -or (Compare-Object $baseline $w) -or !(Select-String run_dc.dat -Pattern 'dynamics step 5 is taking its velocity initial condition' -Quiet)){throw 'review DC warnings'}
"A100-basis 90-mode datacheck completed $(Get-Date -Format s)"
if($Phase -eq 'solve'){
 if (!(Test-Path dc_review.json) -or (Get-Content -Raw dc_review.json | ConvertFrom-Json).release -ne $true){throw 'check review'}
 & abaqus job=run input=run.inp cpus=4 memory=3200mb scratch="$env:TEMP" interactive *> solve.log
 if($LASTEXITCODE -or !(Select-String solve.log -Pattern 'Abaqus JOB run COMPLETED' -Quiet) -or !(Select-String run.sta -Pattern 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' -Quiet) -or !(Select-String run.msg -Pattern '^\s*0\s+ERROR MESSAGES' -Quiet) -or !(Select-String run.msg -Pattern '^\s*0\s+WARNING MESSAGES DURING ANALYSIS' -Quiet) -or (Compare-Object $w (Select-String run.dat -Pattern '^\s*\*\*\*WARNING:'|ForEach-Object Line))){throw 'solve review'}
 "verified native A100-basis MODAL_90 $(Get-Date -Format s)"
}
