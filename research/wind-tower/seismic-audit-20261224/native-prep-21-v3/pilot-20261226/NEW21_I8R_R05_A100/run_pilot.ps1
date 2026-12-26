$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
if($PSScriptRoot -ne 'D:\WT52\I8R\NEW21_pilot_20261226\NEW21_I8R_R05_A100'){throw 'pilot only'}
$env:TEMP="$pwd\scratch";$env:TMP=$env:TEMP;$env:PYTHONDONTWRITEBYTECODE='1';$env:MKL_NUM_THREADS='1';$env:OPENBLAS_NUM_THREADS='1'
$sha='7b8a8fc83fdaa936cc4eedb439afd2be47d4bcd53ba8641612ebb91b25ab1e9e'
$dc=Get-Content datacheck_receipt.json -Raw|ConvertFrom-Json
if($dc.deck_sha256 -ne $sha -or (Get-FileHash run.inp).Hash -ne $sha -or $dc.native_exit -ne 0){throw 'pilot input'}
if(!(Select-String -Path datacheck_console.log -Pattern 'Abaqus JOB run_dc COMPLETED' -Quiet) -or !(Select-String -Path run_dc.dat -Pattern 'ANALYSIS DATACHECK COMPLETE' -Quiet) -or (Select-String run_dc.dat,run_dc.msg -Pattern '^\s*\*\*\*ERROR' -Quiet)){throw 'check'}
$w=Select-String run_dc.dat -Pattern '^\s*\*\*\*WARNING:'|ForEach-Object Line
if($w.Count -ne 12 -or (Compare-Object $w (Select-String ../../I8R_EQ05_A100/check.dat -Pattern '^\s*\*\*\*WARNING:' |ForEach-Object Line))){throw 'review'}
if((Get-PSDrive D).Free -lt 12GB -or (Get-Process standard -ErrorAction SilentlyContinue)){throw 'capacity'}
foreach($f in 'run.odb','run.lck','run.msg','run.sta','run.dat','verified','solve_console.log'){if(Test-Path -LiteralPath $f){throw $f}}
if((Get-FileHash wind_read.py).Hash -ne 'B840B011E79A644F68DD1B26E6DEE1FFAFD13671DEDD73565A3F2B7E7E2C3A5F' -or !(Test-Path base_motion.csv)){throw 'extraction'}
$ag=(Get-FileHash base_motion.csv).Hash
"$(Get-Date -Format o) abaqus job=run input=run.inp cpus=4 memory=3200mb scratch=$env:TEMP interactive / base_motion_sha256=$ag" | Add-Content pilot.log
& abaqus job=run input=run.inp cpus=4 memory=3200mb scratch="$env:TEMP" interactive 2>&1 | Tee-Object -FilePath solve_console.log
if($LASTEXITCODE -ne 0 -or !(Select-String solve_console.log -Pattern 'Abaqus JOB run COMPLETED' -Quiet) -or !(Select-String run.sta -Pattern 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' -Quiet) -or (Test-Path run.lck)){throw 'solve incomplete'}
if((Select-String run.msg,run.dat -Pattern '^\s*\*\*\*ERROR' -Quiet) -or !(Select-String run.msg -Pattern '^\s*0\s+ERROR MESSAGES' -Quiet) -or !(Select-String run.msg -Pattern '^\s*0\s+WARNING MESSAGES DURING ANALYSIS' -Quiet) -or (Compare-Object $w (Select-String run.dat -Pattern '^\s*\*\*\*WARNING:' |ForEach-Object Line))){throw 'review analysis messages'}
if((Get-FileHash base_motion.csv).Hash -ne $ag){throw 'base motion changed'}
"$(Get-Date -Format o) solve verified. Reading ODB only." | Add-Content pilot.log
& abaqus python wind_read.py run.odb . verified 2>&1 | Tee-Object -FilePath extract_console.log
if($LASTEXITCODE -ne 0 -or !(Test-Path verified/summary.json)){throw 'check extraction'}
$s=Get-Content verified/summary.json -Raw|ConvertFrom-Json
if($s.field_frames -ne 601 -or $s.RNA.samples -ne 30000 -or $s.ring_count -ne 72 -or $s.reference_cut_count -ne 143 -or $s.region_count -ne 37 -or $s.missing_RF_frames -ne 0 -or $s.missing_strain_frames -ne 0 -or $s.source_deck_sha256 -ne $sha){throw 'verify extracted fields'}
"$(Get-Date -Format o) extracted. ODB retained. No queued jobs." | Add-Content pilot.log
