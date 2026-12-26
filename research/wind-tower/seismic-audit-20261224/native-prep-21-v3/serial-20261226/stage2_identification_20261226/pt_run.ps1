$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$decks=Get-Content -Raw pt_input.json|ConvertFrom-Json
foreach($job in 'P99','P101'){
 Set-Location -LiteralPath (Join-Path $PSScriptRoot $job)
 if(Test-Path run.sta){
 if((Get-FileHash run.inp).Hash -eq $decks.jobs.$job.sha256 -and (Select-String run.sta -Pattern 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' -Quiet) -and (Select-String solve.log -Pattern 'Abaqus JOB run COMPLETED' -Quiet)){"$job already solved";continue}
 throw "prior work requires review $job"}
 "$job start $(Get-Date -Format s)"
$env:TEMP="$pwd\scratch";$env:TMP=$env:TEMP;$env:PYTHONDONTWRITEBYTECODE='1'
function Confirm-Safe {
 if((Test-Path ../../PAUSE_EQ) -or (Get-FileHash run.inp).Hash -ne $decks.jobs.$job.sha256 -or (Get-Process standard -ErrorAction SilentlyContinue) -or (Get-PSDrive D).Free -lt 2750MB){throw 'pause, capacity, lock or deck'}
}
Confirm-Safe
if((Test-Path run.odb) -or (Test-Path run.sta) -or (Test-Path solve.log)){throw 'existing'}
if(!(Test-Path run_dc.dat)){
& abaqus job=run_dc input=run.inp datacheck cpus=4 memory=3200mb scratch="$env:TEMP" interactive *> dc.log
if($LASTEXITCODE -ne 0){throw 'DC status'}}
if(!(Select-String dc.log -Pattern 'Abaqus JOB run_dc COMPLETED' -Quiet) -or !(Select-String run_dc.dat -Pattern 'ANALYSIS DATACHECK COMPLETE' -Quiet) -or (Select-String run_dc.dat,run_dc.msg -Pattern '^\s*\*\*\*ERROR' -Quiet)){throw 'DC'}
$w=@(Select-String run_dc.dat -Pattern '^\s*\*\*\*WARNING:' |ForEach-Object Line)
$baseline=@(Select-String ../../stage1_synthesis_20261226/run_dc.dat -Pattern '^\s*\*\*\*WARNING:'|ForEach-Object Line)
$w=@($w -replace 'line [0-9]+:', 'line N:');$baseline=@($baseline -replace 'line [0-9]+:', 'line N:')
if($w.Count -ne 12 -or (Compare-Object $baseline $w) -or !(Select-String run_dc.dat -Pattern 'dynamics step 4 is taking its velocity initial condition' -Quiet)){throw 'review warnings'}
"$job dc verified $(Get-Date -Format s)"
Confirm-Safe
& abaqus job=run input=run.inp cpus=4 memory=3200mb scratch="$env:TEMP" interactive *> solve.log
if($LASTEXITCODE -or !(Select-String solve.log -Pattern 'Abaqus JOB run COMPLETED' -Quiet) -or !(Select-String run.sta -Pattern 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' -Quiet) -or !(Select-String run.msg -Pattern '^\s*0\s+ERROR MESSAGES' -Quiet) -or !(Select-String run.msg -Pattern '^\s*0\s+WARNING MESSAGES DURING ANALYSIS' -Quiet) -or (Compare-Object $w ((Select-String run.dat -Pattern '^\s*\*\*\*WARNING:'|ForEach-Object Line) -replace 'line [0-9]+:', 'line N:'))){throw 'solve review'}
"$job verified native solve $(Get-Date -Format s)"
}



