param([int]$Layers=3)
$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$env:TEMP="$pwd\scratch";$env:TMP=$env:TEMP;$env:PYTHONDONTWRITEBYTECODE='1'
if ($Layers -eq 6){
 $deadline=(Get-Date).AddHours(2)
 while(!(Select-String -Path native.out -Pattern 'verified native mesh solve' -Quiet)){
  if((Get-Item native.err).Length -or (Test-Path ../PAUSE_EQ) -or (Get-Date) -gt $deadline){throw 'inspect solver'}
  Start-Sleep -Seconds 5
 }
}
if ((Test-Path ../PAUSE_EQ) -or (Get-PSDrive D).Free -lt 4GB -or (Test-Path "L$Layers/critical.npz")){throw 'pause or existing'}
& abaqus python mesh_read.py $Layers
if ($LASTEXITCODE -ne 0){throw 'reader'}
