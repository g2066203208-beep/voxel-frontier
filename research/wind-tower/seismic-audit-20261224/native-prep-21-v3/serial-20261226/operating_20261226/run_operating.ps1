$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$env:TEMP="$pwd\scratch";$env:TMP=$env:TEMP;$env:PYTHONDONTWRITEBYTECODE='1'
function Confirm-Safe {
 if((Test-Path ../PAUSE_EQ) -or (Get-FileHash run.inp).Hash -ne '5b650a41fc013712024e51d50e030fb96a6232293e33d6ffcb366c7e9cabebf7' -or (Get-Process standard -ErrorAction SilentlyContinue) -or (Get-PSDrive D).Free -lt 14GB){throw 'pause, capacity, lock or deck'}
}
Confirm-Safe
if((Test-Path run.odb) -or (Test-Path run.sta) -or (Test-Path solve.log)){throw 'existing'}
if(!(Test-Path run_dc.dat)){
& abaqus job=run_dc input=run.inp datacheck cpus=4 memory=3200mb scratch="$env:TEMP" interactive *> dc.log
if($LASTEXITCODE -ne 0){throw 'DC status'}}
if(!(Select-String dc.log -Pattern 'Abaqus JOB run_dc COMPLETED' -Quiet) -or !(Select-String run_dc.dat -Pattern 'ANALYSIS DATACHECK COMPLETE' -Quiet) -or (Select-String run_dc.dat,run_dc.msg -Pattern '^\s*\*\*\*ERROR' -Quiet)){throw 'DC'}
$w=@(Select-String run_dc.dat -Pattern '^\s*\*\*\*WARNING:' |ForEach-Object Line)
$baseline=@(Select-String ../NEW21_I8R_R05_A100/run_dc.dat -Pattern '^\s*\*\*\*WARNING:'|ForEach-Object Line)
 $baseline+=@($baseline|Where-Object {$_ -match 'Interpretation of input data is new.*modal'})*2
if($w.Count -ne 14 -or (Compare-Object $baseline $w) -or !(Select-String run_dc.dat -Pattern 'dynamics step 6 is taking its velocity initial condition' -Quiet)){throw 'review warnings'}
Confirm-Safe
& abaqus job=run input=run.inp cpus=4 memory=3200mb scratch="$env:TEMP" interactive *> solve.log
if($LASTEXITCODE -or !(Select-String solve.log -Pattern 'Abaqus JOB run COMPLETED' -Quiet) -or !(Select-String run.sta -Pattern 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' -Quiet) -or !(Select-String run.msg -Pattern '^\s*0\s+ERROR MESSAGES' -Quiet) -or !(Select-String run.msg -Pattern '^\s*0\s+WARNING MESSAGES DURING ANALYSIS' -Quiet) -or (Compare-Object $w (Select-String run.dat -Pattern '^\s*\*\*\*WARNING:'|ForEach-Object Line))){throw 'solve review'}
'verified native operating solve'
