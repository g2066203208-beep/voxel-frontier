$ErrorActionPreference='Stop'
$env:PYTHONDONTWRITEBYTECODE='1'
$limit=(Get-Date).AddHours(3)
$cases=(Get-Content -LiteralPath (Join-Path $PSScriptRoot 'inputs.json') -Raw|ConvertFrom-Json).jobs
foreach($row in $cases){
 $name=$row.job
 if($name -notmatch '^(ES01|EC31)_(99|101)$'){throw 'case'}
 Set-Location -LiteralPath (Join-Path $PSScriptRoot $name)
 if(!$PWD.Path.StartsWith('D:\WT52\')){throw 'drive'}
 while(!(Test-Path verified_solve.json) -or !(Get-Content verified_solve.json -Raw -ErrorAction SilentlyContinue)){
   if((Test-Path ../PAUSE) -or (Test-Path ../../../PAUSE_EQ) -or (Get-Date) -gt $limit){throw 'pause'}
   Start-Sleep -Seconds 7
 }
 if(Test-Path out/readback.json){continue}
 if((Test-Path run.lck) -or (Get-PSDrive D).Free -lt 850MB){throw 'capacity/lock'}
 $env:TEMP="$pwd\scratch";$env:TMP=$env:TEMP;$env:ABAQUS_SCRATCH=$env:TEMP
 $log="read.$(Get-Date -Format yyyyMMddHHmmss).log"
 & 'D:\Abaqus\Commands\abaqus.bat' python ../read_light.py *> $log
 if($LASTEXITCODE -or !(Test-Path out/readback.json) -or !(Select-String -LiteralPath $log -Pattern "READ_OK $name" -Quiet)){throw "check $name $log"}
 "$name read $(Get-Date -Format s)" | Add-Content -LiteralPath ../activity.log
}
Set-Location -LiteralPath $PSScriptRoot
$env:TEMP=$PWD.Path;$env:TMP=$env:TEMP
if(!(Test-Path summary)){
 & python -B -X utf8 compare_light.py
 if($LASTEXITCODE -or !(Test-Path summary/verify.json)){throw 'compare'}
}