$ErrorActionPreference='Stop'
$root=$PSScriptRoot
$base=Join-Path (Split-Path (Split-Path $root -Parent) -Parent) 'stage1_synthesis_20261226'
$ref=(Get-FileHash -LiteralPath (Join-Path $base 'run.inp')).Hash
$manifest=Get-Content -Raw -Encoding utf8 -LiteralPath (Join-Path $root 'inputs.json') |ConvertFrom-Json
if($ref -ne $manifest.reference_sha256 -or $manifest.jobs.Count -ne 4){throw 'base hash'}
$env:PYTHONDONTWRITEBYTECODE='1'
function Read-WarningText([string]$dat){
 $lines=Get-Content -LiteralPath $dat -Encoding utf8
 $blocks=@();$acc=''
 foreach($s in $lines){
  if($s -match '^\s*\*\*\*WARNING:'){
   if($acc){$blocks+=$acc}
   $acc=($s.Trim() -replace 'line [0-9]+:','line N:')
  }elseif($acc -and $s -match '^\s{10,}\S' -and $s -notmatch '^\s*\*'){$acc+=' '+$s.Trim()}
  elseif($acc){$blocks+=$acc;$acc=''}
 }
 if($acc){$blocks+=$acc}
 return $blocks
}
$w0=@(Read-WarningText (Join-Path $base 'run_dc.dat'))
if($w0.Count -ne 12){throw 'baseline review'}
$env:ABAQUS_SCRATCH=''
foreach($row in $manifest.jobs){
 $job=$row.job
 if($job -notmatch '^(ES01|EC31)_(99|101)$'){throw 'scope'}
 $folder=(Resolve-Path -LiteralPath (Join-Path $root $job)).Path
 if($folder -ine (Join-Path $root $job) -or !$folder.StartsWith('D:\WT52\') -or (Get-Item -LiteralPath $folder).Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'not app folder'}
 Set-Location -LiteralPath $folder
 $env:TEMP=Join-Path $folder 'scratch';$env:TMP=$env:TEMP;$env:ABAQUS_SCRATCH=$env:TEMP
 if((Get-FileHash -LiteralPath 'run.inp').Hash -ne $row.sha256){throw 'INP hash'}
 if((Test-Path -LiteralPath '../../PAUSE_EQ') -or (Test-Path -LiteralPath '../PAUSE') -or (Get-Process -Name standard,pre,explicit -ErrorAction SilentlyContinue) -or (Get-PSDrive D).Free -lt 3GB){throw 'check pause/drives'}
 $cmd='D:\Abaqus\Commands\abaqus.bat job=run_dc input=run.inp datacheck cpus=4 memory=3200mb scratch="'+$env:TEMP+'" interactive'
 if(!(Test-Path 'dc.log')){
  if((Get-ChildItem -File -Filter 'run_dc.*') -or (Test-Path 'run.odb')){throw 'existing work'}
  $start=Get-Date
  Write-Output "Begin $job DC $start"
  & 'D:\Abaqus\Commands\abaqus.bat' job=run_dc input=run.inp datacheck cpus=4 memory=3200mb scratch="$env:TEMP" interactive *> 'dc.log'
  if($LASTEXITCODE -ne 0){throw "native exit $LASTEXITCODE $job"}
 }
 if(!(Select-String -LiteralPath dc.log -Pattern 'Abaqus JOB run_dc COMPLETED' -Quiet) -or !(Select-String -LiteralPath run_dc.dat -Pattern 'ANALYSIS DATACHECK COMPLETE' -Quiet) -or !(Test-Path -LiteralPath 'run_dc.msg') -or (Select-String -LiteralPath 'run_dc.dat','run_dc.msg','dc.log' -Pattern '^\s*\*\*\*ERROR|exited with errors|fatal error|license checkout failed' -Quiet)){throw "read logs $job"}
 $w=@(Read-WarningText 'run_dc.dat')
 if($w.Count -ne 12 -or (Compare-Object $w0 $w) -or !(Select-String -LiteralPath run_dc.dat -Pattern 'dynamics step 4 is taking its velocity initial condition' -Quiet)){throw "review warnings $job"}
 $elapsed=(Select-String -LiteralPath 'run_dc.dat' -Pattern 'WALLCLOCK TIME \(SEC\)\s*=\s*(\d+)'|Select-Object -Last 1).Matches[0].Groups[1].Value
 $rec=[ordered]@{job=$job;abaqus=(Select-String -LiteralPath 'dc.log' -Pattern '^Abaqus 20\d\d'|Select-Object -First 1).Line;input_sha256=$row.sha256;type='datacheck';native_dat='ANALYSIS DATACHECK COMPLETE';native_console='Abaqus JOB run_dc COMPLETED';wall_seconds=$elapsed;error=0;warnings=$w;warnings_match_reference=$true;cmd=$cmd;completed_at=(Get-Item dc.log).LastWriteTime.ToString('s')}
 if(!(Test-Path 'dc_receipt.json')){$rec|ConvertTo-Json -Depth 5|Set-Content -LiteralPath 'dc_receipt.json' -Encoding utf8}
 Write-Output "OK $job DC $elapsed s / 12 same warnings"
}
