$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$env:TMP="$pwd\scratch";$env:TEMP=$env:TMP;$env:OPENBLAS_NUM_THREADS='1';$env:MKL_NUM_THREADS='1';$env:OMP_NUM_THREADS='1';$env:PYTHONDONTWRITEBYTECODE='1'
$deadline=(Get-Date).AddHours(2)
while(!(Test-Path pulse_history.json)){
 if((Test-Path ../PAUSE_EQ) -or (Get-Date) -gt $deadline -or (Get-Item after.err).Length -gt 0){throw 'review read'}
 Start-Sleep 6
}
python -B -u validate.py *> check.log
if($LASTEXITCODE -or !(Select-String check.log -Pattern 'VALIDATED' -Quiet)){throw 'review basis before proceeding'}
python -B -u direction.py *> sweep.log
if($LASTEXITCODE){throw 'review direction'}
'analysis complete'