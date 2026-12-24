$ErrorActionPreference='Stop'
$root=$PSScriptRoot
Set-Location $root
$env:TEMP=$root;$env:TMP=$root;$env:PYTHONDONTWRITEBYTECODE='1'
foreach($r in (Import-Csv queue98.csv | Where-Object kind -eq wind | Sort-Object @{Expression={[double]$_.speed_mps};Descending=$true},tier,case_id,model)){
 Set-Location $root
 $key=$r.case_id+'_'+$r.model
 $d="$root/jobs/$key"
 if((Get-PSDrive D).Free -lt 6GB){throw 'disk'}
 if(!(Test-Path "$d/run.inp")){
  $p="$root/"+$r.artifact_id
  python -B "$p/prepare_output_v2.py" materialize --package "$p" --case $r.case_id --model $r.model --dest "$d" --profile fine
  if($LASTEXITCODE){throw 'materialize'}
 }
 Set-Location $d
 if((Get-FileHash run.inp).Hash -ne $r.expected_deck_sha256){throw 'hash'}
 if(Test-Path native.json){continue}
 $start=Get-Date
 "$key $start" | Add-Content "$root/progress.log"
 if(!(Test-Path run_dc.dat)){& ./RUN_CHECK.ps1 *> launch.log}
 if(!(Test-Path datacheck_receipt.json) -or !(Test-Path run_dc.msg) -or !(Select-String datacheck_console.log -Pattern 'Abaqus JOB run_dc COMPLETED' -Quiet)){throw 'incomplete'}
 $logs='run_dc.dat','run_dc.msg','datacheck_console.log'
 $err=@(Select-String -Path $logs -Pattern '^\s*\*\*\*ERROR|Abaqus Error:')
 $warn=@(Select-String -Path $logs -Pattern '^\s*\*\*\*WARNING' -Context 0,8)
 $warn | Out-String -Width 240 | Set-Content warnings.txt
 if($err.Count){throw 'native errors'}
 [ordered]@{key=$key;sha=$r.expected_deck_sha256;seconds=((Get-Date)-$start).TotalSeconds;warnings=$warn.Count;errors=$err.Count;state='DC_COMPLETED_REVIEW_REQUIRED'} | ConvertTo-Json | Set-Content native.json
 "$key DC completed warnings=$($warn.Count)" | Add-Content "$root/progress.log"
}

