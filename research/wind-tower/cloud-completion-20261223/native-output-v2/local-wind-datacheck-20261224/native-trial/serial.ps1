$ErrorActionPreference='Stop'
$root=$PSScriptRoot
Set-Location $root
$env:TEMP=$root;$env:TMP=$root;$env:PYTHONDONTWRITEBYTECODE='1'
function Write-WindStatus($s){"$(Get-Date -Format s) $key $s" | Add-Content "$root/serial.log"}
$lock=[IO.File]::Open("$root/serial.lock",'OpenOrCreate','ReadWrite','None')
try{
$rows=Import-Csv queue98.csv | Where-Object kind -eq wind | Sort-Object @{Expression={[double]$_.speed_mps};Descending=$true},tier,case_id,model
if($rows.Count -ne 96){throw 'queue'}
foreach($r in $rows){
 Set-Location $root
 $key=$r.case_id+'_'+$r.model
 $d="$root/screen/$key"
 $ref="$root/jobs/$key"
 Write-WindStatus 'inspect'
 while(Test-Path "$d/run.lck"){Start-Sleep 60}
 if(!(Test-Path "$d/run.odb")){
  if(Test-Path "$d/production.log"){throw 'previous submission requires review'}
  while((Get-PSDrive D).Free -lt 11GB){Write-WindStatus 'disk hold';Start-Sleep 300}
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
  Write-WindStatus 'solve'
  & ./RUN_CHECK.ps1 -Solve -Reviewed *> production.log
 }
 Set-Location $d
 if(!(Select-String run.sta -Pattern 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' -Quiet)){throw 'sta'}
 for($i=0;$i -lt 180 -and !(Test-Path extracted/summary.json);$i++){Start-Sleep 20}
 $s=Get-Content extracted/summary.json -Raw|ConvertFrom-Json
 if($s.missing_RF_frames -ne 0 -or $s.missing_strain_frames -ne 0 -or $s.ring_count -ne 72 -or $s.reference_cut_count -ne 143 -or $s.source_deck_sha256 -ne (Get-FileHash run.inp).Hash){throw 'extraction'}
 Write-WindStatus 'extracted; retain ODB pending archive'
}
}catch{Write-WindStatus $_.Exception.Message;throw}finally{$lock.Dispose()}

