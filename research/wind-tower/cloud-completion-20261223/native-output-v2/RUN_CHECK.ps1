param([int]$CPUs=4,[int]$MemoryMB=3600,[switch]$Solve,[switch]$Reviewed)
$ErrorActionPreference='Stop'
$root=$PSScriptRoot
if (-not $root.StartsWith('D:\',[System.StringComparison]::OrdinalIgnoreCase)) {throw 'Extract and materialize the job on D: first.'}
if ($CPUs -lt 1 -or $MemoryMB -lt 512) {throw 'Invalid resource request'}
Set-Location $root
if (-not (Test-Path 'job.json') -or -not (Test-Path 'run.inp')) {throw 'Missing job receipt/input.'}
$r=Get-Content job.json -Raw | ConvertFrom-Json
$sha=(Get-FileHash run.inp -Algorithm SHA256).Hash.ToLowerInvariant()
if ($sha -ne $r.deck_sha256) {throw 'Input hash mismatch.'}
Get-Command abaqus -ErrorAction Stop | Out-Null
$drive=Get-PSDrive D
Write-Host ("Free D: {0:N1} GiB; expected field frames {1}. Inspect available disk space before solving." -f ($drive.Free/1GB),$r.expected_max_frames)
if (-not (Test-Path scratch)) {New-Item -ItemType Directory scratch | Out-Null}
if (-not $Solve) {
  if (Test-Path run_dc.dat) {throw 'Existing datacheck files: preserve them, use a new directory if another check is needed.'}
  & abaqus job=run_dc input=run.inp datacheck cpus=$CPUs memory="${MemoryMB}mb" scratch="$root\scratch" interactive 2>&1 | Tee-Object -FilePath datacheck_console.log
  if ($LASTEXITCODE -ne 0 -or -not (Test-Path run_dc.dat)) {throw 'Data Check failed or .dat missing.'}
  if (Select-String -Path run_dc.dat,datacheck_console.log -Pattern '^\s*\*\*\*ERROR','Abaqus Error:' -Quiet) {throw 'Native error markers found. Review logs.'}
  @{deck_sha256=$sha;native_exit=0;status='REVIEW_REQUIRED';checked_utc=[DateTime]::UtcNow.ToString('o')} | ConvertTo-Json | Set-Content -Encoding UTF8 datacheck_receipt.json
  Write-Host 'Native Data Check returned exit 0. Review .dat/.msg and warning output (including S/E/RF); this is NOT a solve.'
} else {
  if (-not $Reviewed -or -not (Test-Path datacheck_receipt.json)) {throw 'Review the native Data Check first; then explicitly set -Solve -Reviewed.'}
  $dc=Get-Content datacheck_receipt.json -Raw | ConvertFrom-Json
  if ($dc.deck_sha256 -ne $sha -or $dc.native_exit -ne 0) {throw 'Data Check receipt mismatch.'}
  if ((Test-Path run.odb) -or (Test-Path run.lck) -or (Test-Path run.sta)) {throw 'Existing solver files: never overwrite.'}
  & abaqus job=run input=run.inp cpus=$CPUs memory="${MemoryMB}mb" scratch="$root\scratch" interactive 2>&1 | Tee-Object -FilePath solve_console.log
  if ($LASTEXITCODE -ne 0 -or -not (Test-Path run.odb)) {throw 'Native solve failed; inspect logs.'}
  if (-not (Test-Path run.sta) -or -not (Select-String -Path run.sta -Pattern 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' -Quiet)) {throw 'Successful termination not confirmed by .sta.'}
  & abaqus python extract_full_v2.py run.odb "$root" "$root\extracted"
  if ($LASTEXITCODE -ne 0) {throw 'ODB extraction incomplete; retain original ODB and inspect summary.'}
}
