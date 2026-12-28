param([string]$Only='')
$ErrorActionPreference='Stop'
$root=$PSScriptRoot
$manifest=Get-Content -Raw -LiteralPath (Join-Path $root 'inputs.json')|ConvertFrom-Json
function Read-InpWarnings([string]$file) {
 @(Select-String -LiteralPath $file -Pattern '^\s*\*\*\*WARNING:'|ForEach-Object { $_.Line.Trim() -replace 'line [0-9]+:', 'line N:' })
}
foreach($row in $manifest.jobs){
 $name=$row.job
 if($Only -and ($Only -ne $name)){continue}
 if($name -notmatch '^(ES01|EC31)_(99|101)$'){throw 'scope'}
 Set-Location -LiteralPath (Join-Path $root $name)
 if(!$PWD.Path.StartsWith('D:\WT52\') -or (Get-FileHash run.inp).Hash -ne $row.sha256){throw 'drive/hash'}
 $env:TEMP="$pwd\scratch";$env:TMP=$env:TEMP;$env:ABAQUS_SCRATCH=$env:TEMP;$env:PYTHONDONTWRITEBYTECODE='1'
 $dc=Get-Content dc_receipt.json -Raw|ConvertFrom-Json
 if($dc.input_sha256 -ne $row.sha256 -or !$dc.warnings_match_reference -or $dc.error -ne 0 -or !(Select-String run_dc.dat -Pattern 'ANALYSIS DATACHECK COMPLETE' -Quiet) -or !(Select-String dc.log -Pattern 'Abaqus JOB run_dc COMPLETED' -Quiet)){throw 'DC status'}
 $w=Read-InpWarnings 'run_dc.dat'
 if($w.Count -ne 12 -or (Compare-Object $w (Read-InpWarnings '../../../stage1_synthesis_20261226/run_dc.dat'))){throw 'warning review'}
 if((Test-Path ../PAUSE) -or (Test-Path ../../../PAUSE_EQ) -or (Test-Path run.lck)){throw 'pause/lock'}
 if(!(Test-Path solve.log)){
  if((Test-Path run.odb) -or (Test-Path run.sta) -or (Get-Process -Name standard,pre,explicit -ErrorAction SilentlyContinue) -or ((Get-PSDrive D).Free -lt 2750MB)){throw 'prior work/lock/capacity'}
  "$name start $(Get-Date -Format s)" | Add-Content -LiteralPath ../activity.log
  & 'D:\Abaqus\Commands\abaqus.bat' job=run input=run.inp cpus=4 memory=3200mb scratch="$env:TEMP" interactive *> solve.log
  if($LASTEXITCODE){throw "exit $LASTEXITCODE $name"}
 }
 if(!(Select-String solve.log -Pattern 'Abaqus JOB run COMPLETED' -Quiet) -or !(Select-String run.sta -Pattern 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' -Quiet) -or !(Select-String run.msg -Pattern '^\s*0\s+ERROR MESSAGES' -Quiet) -or !(Select-String run.msg -Pattern '^\s*0\s+WARNING MESSAGES DURING ANALYSIS' -Quiet) -or (Compare-Object $w (Read-InpWarnings 'run.dat')) -or (Test-Path run.lck)){throw "solve review $name"}
 if(!(Test-Path verified_solve.json)){
 $h=(Get-FileHash run.odb).Hash
 $p=[ordered]@{case=$name;time=(Get-Item solve.log).LastWriteTime.ToString('s');input_sha256=$row.sha256;size=(Get-Item run.odb).Length;odb_sha256=$h;status='native Abaqus/Standard complete';warnings_input=12;warnings_during_analysis=0;errors=0;command='abaqus job=run input=run.inp cpus=4 memory=3200mb scratch=./scratch interactive'}
 $p|ConvertTo-Json|Set-Content -LiteralPath verified_solve.json -Encoding utf8
 "$name verified $(Get-Date -Format s)"|Add-Content -LiteralPath ../activity.log
 }
}
