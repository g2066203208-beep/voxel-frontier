$ErrorActionPreference='Stop'
$root=$PSScriptRoot
Set-Location $root
$env:TEMP=$root;$env:TMP=$root;$env:PYTHONDONTWRITEBYTECODE='1'
function Write-WindStatus($s){"$(Get-Date -Format s) $key $s" | Add-Content "$root/overlap_A100.log"}
$lock=[IO.File]::Open("$root/overlap.lock",'OpenOrCreate','ReadWrite','None')
try{
$rows=Import-Csv queue98.csv | Where-Object kind -eq wind | Where-Object model -eq A100 | Sort-Object @{Expression={[double]$_.speed_mps};Descending=$true},tier,case_id,model
if($rows.Count -ne 48){throw 'queue'}

$key='queue'
Write-WindStatus 'overlap watcher started'
while(!(Test-Path "$root/PAUSE_A100")){
 Set-Location $root
 $active=Get-ChildItem "$root/screen" -Directory | Where-Object { (Test-Path "$_/verified/initial.json") -and !(Test-Path "$_/verified/summary.json") -and !(Test-Path "$_/run.lck") -and (Test-Path "$_/run.odb") }
 foreach($old in $active){
  $index=[array]::IndexOf(@($rows | ForEach-Object {$_.case_id+'_'+$_.model}),$old.Name)
  if($index -lt 0 -or $index -ge ($rows.Count-1)){continue}
  $r=$rows[$index+1]
  if($r.model -ne "A100"){throw "A100 only"};$key=$r.case_id+'_'+$r.model
  $d="$root/screen/$key"
  $ref="$root/jobs/$key"
  if((Test-Path "$d/production.log") -or (Test-Path "$d/run.odb") -or (Test-Path "$d/remote_verified.json") -or (Get-ChildItem "$root/screen/*/*.lck")){continue}
  if(!(Select-String "$old/run.sta" -Pattern 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' -Quiet) -or !(Select-String "$old/production.log" -Pattern 'Abaqus JOB run COMPLETED' -Quiet)){continue}
  if(!(Get-Content "$old/run.msg" -Tail 24 | Select-String '^\s*0\s+ERROR MESSAGES')){continue}
  if(!(Get-Content "$old/run.msg" -Tail 24 | Select-String '^\s*0\s+WARNING MESSAGES DURING ANALYSIS')){continue}
  if($old.LinkType -or $old.Parent.LinkType -or $old.Parent.FullName -ne "$root\screen"){throw 'path'}
  $sim="$old/run.sim"
  if((Test-Path $sim) -and (Get-PSDrive D).Free -lt 23GB){
   if((Get-Item $sim).LinkType){throw 'link'}
   Remove-Item -LiteralPath $sim
   Write-WindStatus "removed completed standalone SIM for $old"
  }
  if((Get-PSDrive D).Free -lt 23GB -or (Test-Path "$old/verified/summary.json")){continue}
  if((Get-Content "$old/production.log" -Tail 3) -match "^frame (1[89]|2[0-9])[0-9]{2} "){continue}
  Write-WindStatus "preparing while reading $old"
  if(!(Test-Path "$ref/native.json") -or (Get-FileHash "$ref/run.inp").Hash -ne $r.expected_deck_sha256){throw 'fine'}
  $p="$root/"+$r.artifact_id
  if(!(Test-Path "$d/run.inp")){python -B "$p/prepare_output_v2.py" materialize --package $p --case $r.case_id --model $r.model --dest $d --profile screen}
  $raw=[IO.File]::ReadAllText("$ref/run.inp")
  $new=[IO.File]::ReadAllText("$d/run.inp")
  if($new.Replace('*Output, field, op=NEW, frequency=50'+"`n",'*Output, field, op=NEW, frequency=10'+"`n") -cne $raw){throw 'diff'}
  Set-Location $d
  $env:TEMP="$d/scratch";$env:TMP=$env:TEMP
  New-Item -ItemType Directory -Force scratch | Out-Null
  if(!(Test-Path run_dc.dat)){& ./RUN_CHECK.ps1 *> launch.log}
  if(!(Select-String datacheck_console.log -Pattern 'Abaqus JOB run_dc COMPLETED' -Quiet) -or (Select-String run_dc.dat,run_dc.msg -Pattern '^\s*\*\*\*ERROR' -Quiet)){throw 'check'}
  $w=Select-String "$root/jobs/U50_1EWM50_S01_YM8_A100/run_dc.dat" -Pattern 'WARNING:' | ForEach-Object Line
  if($w.Count -ne 12 -or (Compare-Object $w (Select-String run_dc.dat -Pattern 'WARNING:' | ForEach-Object Line))){throw 'warning mismatch'}
  if((Test-Path "$old/verified/summary.json") -or (Test-Path "$root/PAUSE_A100") -or (Get-ChildItem "$root/screen/*/*.lck") -or (Test-Path production.log)){continue}
  Write-WindStatus 'overlap solve'
  $launcher=(Get-Content RUN_CHECK.ps1 -Raw).Replace('python extract_full_v2.py','python ../../wind_read.py').Replace('root\extracted','root\verified')
  if($launcher -notmatch 'wind_read.py' -or $launcher -notmatch 'root\\verified'){throw 'launcher'}
  $launcher | Set-Content RUN_VERIFIED.ps1

  $child=Start-Process -FilePath (Get-Process -Id $PID).Path -ArgumentList '-NoProfile','-Command','"& ./RUN_VERIFIED.ps1 -Solve -Reviewed *> production.log"' -WorkingDirectory $d -WindowStyle Hidden -PassThru
  Write-WindStatus "worker $($child.Id)"
  Start-Sleep 30
 }
 Start-Sleep 15
}
}catch{Write-WindStatus $_.Exception.Message;throw}finally{$lock.Dispose()}



