$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$env:TEMP="$pwd\scratch";$env:TMP=$env:TEMP;$env:PYTHONDONTWRITEBYTECODE='1'
$deadline=(Get-Date).AddHours(2)
foreach($id in 'P99','P101'){
 $log=if($id -eq 'P99'){'paired'}else{'resume'}
 while(!(Select-String -Path "$log.out" -Pattern "$id verified native solve" -Quiet)){
  if((Get-Item "$log.err").Length -or (Test-Path ../PAUSE_EQ) -or (Get-Date) -gt $deadline){throw 'inspect solver'}
  Start-Sleep -Seconds 8
 }
 if ((Test-Path ../PAUSE_EQ) -or (Get-PSDrive D).Free -lt 900MB){throw 'pause'}
 if (Test-Path "$id/local.npz"){continue}
 & abaqus python pt_read.py $id *> "$id/extract.log"
 if($LASTEXITCODE -or !(Select-String -Path "$id/extract.log" -Pattern "READ_OK $id" -Quiet)){throw "review $id"}
}
