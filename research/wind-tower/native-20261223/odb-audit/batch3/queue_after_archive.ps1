$ErrorActionPreference='Stop'
$root='D:\WT52\I7R6'
function Write-Record([string]$msg){$line="$(Get-Date -Format s) $case $msg";Add-Content -LiteralPath "$root\queue.log" -Value $line;Write-Output $line}
foreach($eq in 'EQ04','EQ05','EQ02','EQ06','EQ01','EQ07'){
 foreach($model in 'A100','IR120'){
 $case=$eq+'_'+$model
 Set-Location -LiteralPath "$root\$case"
 $env:TEMP="$root\$case\scratch";$env:TMP=$env:TEMP
 $meta=Get-Content preflight.json -Raw | ConvertFrom-Json
 if((Get-FileHash run.inp).Hash -ne $meta.deck_sha256){throw 'input changed'}
 if((Test-Path run.sta) -and (Select-String -Path run.sta -SimpleMatch -Pattern 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' -Quiet)){
  if(!(Test-Path run.odb)){
   if(!(Test-Path receipt3.json) -or !(Test-Path run_audit.zip)){throw "Completed $case lacks archive. Do not rerun."}
   $proof=Get-Content receipt3.json -Raw|ConvertFrom-Json
   if(!$proof.verified -or $proof.source_sha256 -ne (Get-Content odb.sha256 -Raw).Trim() -or $proof.archive_sha256 -ne (Get-FileHash run_audit.zip).Hash){throw "Archive mismatch $case"}
  }
  Write-Record 'verified completion, skip';continue
 }
 if((Test-Path receipt3.json) -or (Test-Path run_audit.zip)){throw "Archive exists $case. Stop before resubmit."}

 if(Test-Path run.odb){Write-Record 'ODB exists, no resubmit';continue}
 if((Get-PSDrive D).Free -lt (3GB+33000000*[double]$meta.source.end_time_s)){Write-Record 'disk guard';break  }
 if(!(Test-Path check.dat)){
 Write-Record 'check'
 abaqus job=check input=run.inp datacheck cpus=4 scratch=$env:TEMP interactive >check.txt 2>&1
 }
 if(!(Test-Path check.dat) -or !(Select-String -Path check.txt -SimpleMatch -Pattern 'Abaqus JOB check COMPLETED' -Quiet) -or (Select-String -Path check.dat,check.msg -Pattern '^\s*\*\*\*ERROR' -Quiet)){Write-Record 'check failed';throw 'check'}
 Write-Record 'solving'
 abaqus job=run input=run.inp cpus=4 scratch=$env:TEMP interactive >solve.txt 2>&1
 if(!(Test-Path run.sta) -or !(Select-String -Path run.sta -SimpleMatch -Pattern 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' -Quiet)){Write-Record 'failed';throw 'solve'}
 Write-Record 'solved'
 }
}


