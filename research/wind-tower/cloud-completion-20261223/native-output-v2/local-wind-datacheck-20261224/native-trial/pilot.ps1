param([string]$m)
$ErrorActionPreference='Stop'
$key="U50_1EWM50_S01_YM8_$m"
Set-Location "$PSScriptRoot/screen/$key"
$env:TEMP="$pwd/scratch";$env:TMP=$env:TEMP;$env:PYTHONDONTWRITEBYTECODE='1'
if(!(Select-String datacheck_console.log -Pattern 'Abaqus JOB run_dc COMPLETED' -Quiet) -or (Select-String run_dc.dat,run_dc.msg -Pattern '^\s*\*\*\*ERROR' -Quiet)){throw 'check'}
$ref=Select-String "$PSScriptRoot/jobs/$key/run_dc.dat" -Pattern 'WARNING:' | ForEach-Object Line
if($ref.Count -ne 12 -or (Compare-Object $ref (Select-String run_dc.dat -Pattern 'WARNING:' | ForEach-Object Line))){throw 'warning mismatch'}
if((Get-PSDrive D).Free -lt 9GB){throw 'disk'}
& ./RUN_CHECK.ps1 -Solve -Reviewed *> production.log

