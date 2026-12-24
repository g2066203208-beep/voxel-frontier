$ErrorActionPreference='Stop'
foreach($r in (Import-Csv "$PSScriptRoot/jobs.csv" | Select-Object -First 2)){
 $n=$r.case_id+'_'+$r.model
 Set-Location "$PSScriptRoot/$n"
 if((Get-FileHash run.inp).Hash -ne $r.screen_sha256 -or !(Select-String check.txt -Pattern 'Abaqus JOB check COMPLETED' -Quiet) -or (Select-String -Path check.dat,check.msg -Pattern '^\s*\*\*\*ERROR' -Quiet)){throw 'check'}
 if((Test-Path run.sta) -and (Select-String run.sta -Pattern 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' -Quiet)){continue}
 if((Test-Path run.odb) -or (Test-Path run.lck) -or (Get-PSDrive D).Free -lt 10GB){throw 'review'}
 $env:TEMP="$pwd/scratch";$env:TMP=$env:TEMP
 "$n $(Get-Date -Format s) start" | Add-Content "$PSScriptRoot/pair.log"
 abaqus job=run input=run.inp cpus=4 scratch=$env:TEMP interactive >solve.txt 2>&1
 if(!(Test-Path run.sta) -or !(Select-String run.sta -Pattern 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' -Quiet)){throw 'solve'}
 "$n $(Get-Date -Format s) solved" | Add-Content "$PSScriptRoot/pair.log"
}

