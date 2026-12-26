$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$env:TMP="$pwd\scratch";$env:TEMP=$env:TMP;$env:OPENBLAS_NUM_THREADS='1';$env:MKL_NUM_THREADS='1';$env:OMP_NUM_THREADS='1';$env:PYTHONDONTWRITEBYTECODE='1'
$deadline=(Get-Date).AddHours(2)
while(!(Select-String reviewed.out -Pattern 'verified native pulse solve' -Quiet)){
 if((Test-Path ../PAUSE_EQ) -or (Get-Date) -gt $deadline -or (Get-Item reviewed.err).Length -gt 0){throw 'review solve before read'}
 Start-Sleep 10
}
if((Test-Path run.lck) -or (Test-Path ../PAUSE_EQ) -or (Test-Path pulse_history.json)){throw 'pause, lock or duplicate read'}
& abaqus python read_pulse.py *> read.log
if($LASTEXITCODE -or !(Test-Path pulse_history.json)){throw 'read failed'}
'read complete'