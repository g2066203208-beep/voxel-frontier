$root=$PSScriptRoot
foreach($r in (Import-Csv "$root/jobs.csv" | Select-Object -First 2)){
 $name=$r.case_id+'_'+$r.model
 Set-Location "$root/$name"
 $env:TEMP="$pwd/scratch";$env:TMP=$env:TEMP
 if((Get-FileHash run.inp).Hash -ne $r.screen_sha256){throw 'hash'}
 if(!(Test-Path check.txt)){abaqus job=check input=run.inp datacheck cpus=4 scratch=$env:TEMP interactive >check.txt 2>&1}
 Get-Content check.txt -Tail 3
}

