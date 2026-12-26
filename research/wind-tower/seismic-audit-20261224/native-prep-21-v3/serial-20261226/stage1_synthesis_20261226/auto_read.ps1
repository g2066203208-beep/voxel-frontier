$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$env:TEMP="$pwd\scratch";$env:TMP=$env:TEMP;$env:PYTHONDONTWRITEBYTECODE='1'
$deadline=(Get-Date).AddHours(2)
while(!(Select-String -Path circ.out -Pattern 'verified native circumferential solve' -Quiet)){
 if((Get-Item circ.err).Length -or (Test-Path ../PAUSE_EQ) -or (Get-Date) -gt $deadline){throw 'inspect solver'}
 Start-Sleep -Seconds 6
}
if ((Test-Path ../PAUSE_EQ) -or (Get-PSDrive D).Free -lt 3GB -or (Test-Path C48/critical.npz)){throw 'pause or existing'}
& abaqus python circ_read.py
if($LASTEXITCODE){throw 'reader'}