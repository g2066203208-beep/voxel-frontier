param([string]$Model)
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$env:TEMP="$pwd";$env:TMP=$env:TEMP;$env:PYTHONDONTWRITEBYTECODE='1'
$n="U50_1EWM50_S01_YM8_$Model"
$d="$pwd/screen/$n"
if(!(Test-Path "$d/run.inp")){python -B 17735906936/prepare_output_v2.py materialize --package "$pwd/17735906936" --case U50_1EWM50_S01_YM8 --model $Model --dest $d --profile screen}
if(!(Test-Path "$d/run.inp")){throw 'materialize'}
$raw=[IO.File]::ReadAllText("$pwd/jobs/$n/run.inp")
$new=[IO.File]::ReadAllText("$d/run.inp")
if($new.Replace('*Output, field, op=NEW, frequency=50'+"`n",'*Output, field, op=NEW, frequency=10'+"`n") -cne $raw){throw 'diff'}
Set-Location $d
if(!(Test-Path run_dc.dat)){& ./RUN_CHECK.ps1 *> launch.log}
Get-Content launch.log -Tail 3

