$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$env:TEMP="$pwd\scratch";$env:TMP=$env:TEMP;$env:PYTHONDONTWRITEBYTECODE='1'
$deadline=(Get-Date).AddHours(2)
while(!(Select-String -Path native.out -Pattern 'verified native N100 solve' -Quiet)){
 if((Get-Item native.err).Length -or (Test-Path ../PAUSE_EQ) -or (Get-Date) -gt $deadline){throw 'inspect solver'}
 Start-Sleep -Seconds 8
}
if ((Test-Path ../PAUSE_EQ) -or (Get-PSDrive D).Free -lt 860MB -or (Test-Path WE_114_D05.npz)){throw 'pause or existing'}
& abaqus python mat_read.py
if($LASTEXITCODE){throw 'reader'}
