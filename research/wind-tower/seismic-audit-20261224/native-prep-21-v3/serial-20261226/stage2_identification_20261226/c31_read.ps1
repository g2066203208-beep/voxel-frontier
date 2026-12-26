$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$env:TEMP="$pwd\scratch";$env:TMP=$env:TEMP;$env:PYTHONDONTWRITEBYTECODE='1'
$deadline=(Get-Date).AddHours(2)
while(!(Select-String -Path c31.out -Pattern 'verified native C31 solve' -Quiet)){
 if((Get-Item c31.err).Length -or (Test-Path ../PAUSE_EQ) -or (Get-Date) -gt $deadline){throw 'inspect solver'}
 Start-Sleep -Seconds 6
}
if ((Test-Path ../PAUSE_EQ) -or (Get-PSDrive D).Free -lt 1500MB -or (Test-Path C96/critical.npz)){throw 'pause or existing'}
& abaqus python c31_read.py
if($LASTEXITCODE){throw 'reader'}
