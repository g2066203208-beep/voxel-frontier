param([int]$CPUs=4,[int]$MemoryMB=3600,[switch]$ReviewedRelease)
$ErrorActionPreference='Stop'
if(-not $ReviewedRelease){throw 'HOLD: explicit release for native Data Check required. Do not use before advisor input review.'}
$root=$PSScriptRoot
if($root -notmatch '^[dD]:\\'){throw 'Use a new D: job directory.'}
Set-Location -LiteralPath $root
if(-not(Test-Path job.json) -or -not(Test-Path run.inp)){throw 'Missing job receipt or run.inp.'}
$r=Get-Content -Raw job.json|ConvertFrom-Json
$h=(Get-FileHash run.inp -Algorithm SHA256).Hash.ToLowerInvariant()
if($h -ne $r.deck_sha256){throw 'Input hash mismatch.'}
if($CPUs -lt 1 -or $MemoryMB -lt 512){throw 'Invalid CPU or memory request.'}
$null=Get-Command abaqus -ErrorAction Stop
if(Test-Path run_dc.dat){throw 'Prior check exists; preserve it.'}
if(-not(Test-Path scratch)){New-Item -ItemType Directory scratch|Out-Null}
& abaqus job=run_dc input=run.inp datacheck cpus=$CPUs memory="${MemoryMB}mb" scratch="$root\scratch" interactive 2>&1|Tee-Object -FilePath datacheck_console.log
$exitcode=$LASTEXITCODE
$log=Get-Content -Raw datacheck_console.log
if($exitcode -ne 0 -or -not(Test-Path run_dc.dat) -or $log -notmatch '(?im)Abaqus\s+JOB\s+\S+\s+COMPLETED' -or $log -match '(?im)ABORTED|exited with errors'){throw 'Native Data Check completion not verified.'}
$files=@('run_dc.dat','run_dc.msg','datacheck_console.log')|Where-Object{Test-Path $_}
if(Select-String -Path $files -Pattern '^\s*\*\*\*ERROR','Abaqus Error:' -Quiet){throw 'Native errors detected.'}
@{deck_sha256=$h;native_exit=$exitcode;status='REVIEW_REQUIRED';checked_utc=[DateTime]::UtcNow.ToString('o')}|ConvertTo-Json|Set-Content -Encoding UTF8 datacheck_receipt.json
Write-Host 'Data Check only. Review all warnings and actual output support. No production solve submitted.'
