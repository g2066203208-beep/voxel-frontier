param(
 [Parameter(Mandatory=$true)][ValidateSet("A100","IR120")][string]$Model,
 [int]$Cpus=4,
 [int]$MemoryMB=3600,
 [switch]$Solve
)
$ErrorActionPreference="Stop"
Set-Location -LiteralPath $PSScriptRoot
$root=(Get-Location).Path
if ($root -notmatch '^[dD]:\\') { throw "Use a NEW directory on the D: drive." }
if ($Cpus -lt 1 -or $MemoryMB -lt 512) { throw "Invalid local resource settings." }
$null=Get-Command abaqus -ErrorAction Stop
$manifest=Get-Content -Raw -LiteralPath (Join-Path $root 'file_manifest.json') | ConvertFrom-Json
$inp=$Model+"_EWM_STATIC.inp"
$src=Join-Path $root $inp
$entry=$manifest.PSObject.Properties[$inp].Value
if ((Get-FileHash -Algorithm SHA256 -LiteralPath $src).Hash.ToLower() -ne $entry.sha256.ToLower()) { throw "Input SHA256 mismatch." }
$dcdir=Join-Path $root ($Model+"_DC")
if ($Solve) {
 $pass=Join-Path $dcdir "DATA_CHECK_RECEIPT.json"
 if (-not (Test-Path -LiteralPath $pass)) { throw "No successful native Data Check receipt. Run Data Check and review warnings first." }
 $rec=Get-Content -Raw -LiteralPath $pass | ConvertFrom-Json
 if ($rec.input_sha256 -ne $entry.sha256 -or -not $rec.completed) { throw "Data Check does not match this input." }
 $dest=Join-Path $root ($Model+"_SOLVE")
 $job=$Model+"_EWM"
} else {
 $dest=$dcdir; $job=$Model+"_CHECK"
}
if (Test-Path -LiteralPath $dest) { throw "Output directory already exists. Preserve it and use a fresh copy; nothing overwritten." }
New-Item -ItemType Directory -Path $dest | Out-Null
Copy-Item -LiteralPath $src -Destination (Join-Path $dest $inp)
'direct_solver=DMP' | Set-Content -Encoding ASCII (Join-Path $dest 'abaqus_v6.env')
Push-Location -LiteralPath $dest
try {
 $arguments=@("job=$job","input=$inp","cpus=$Cpus","memory=$MemoryMB mb","interactive")
 if (-not $Solve) { $arguments+= "datacheck" }
 Write-Host ("Native Abaqus: "+($arguments -join " "))
 & abaqus @arguments 2>&1 | Tee-Object -FilePath console.log
 $exitcode=$LASTEXITCODE
 $log=Get-Content -Raw -LiteralPath console.log
 $nativeFiles=@("$job.dat","$job.msg","$job.sta") | Where-Object {Test-Path -LiteralPath $_}
 if ($exitcode -ne 0 -or $nativeFiles.Count -eq 0 -or $log -notmatch '(?im)Abaqus\s+JOB\s+\S+\s+COMPLETED' -or $log -match '(?im)Abaqus\s+JOB\s+\S+\s+ABORTED|exited with errors') { throw "Native completion not verified; review console/dat/msg/sta." }
 foreach ($n in $nativeFiles) {
  $data=Get-Content -Raw -LiteralPath $n
  if ($data -match '(?im)^\s*\*\*\*ERROR\b|THE ANALYSIS HAS NOT BEEN COMPLETED') { throw "Native error in $n." }
 }
 if (-not $Solve) {
  @{completed=$true;input_sha256=$entry.sha256;job=$job;exit_code=$exitcode;warning_review_required=$true} | ConvertTo-Json | Set-Content -Encoding ASCII DATA_CHECK_RECEIPT.json
  Write-Host "Data Check completion marker found. Review warnings manually before using -Solve."
 } else {
  if (-not (Test-Path "$job.odb") -or -not (Test-Path "$job.sta") -or (Get-Content -Raw "$job.sta") -notmatch 'COMPLETED SUCCESSFULLY') { throw "ODB or successful solver status missing." }
  @{completed=$true;input_sha256=$entry.sha256;job=$job;odb_sha256=(Get-FileHash "$job.odb" -Algorithm SHA256).Hash.ToLower();exit_code=$exitcode} | ConvertTo-Json | Set-Content -Encoding ASCII SOLVE_RECEIPT.json
  Write-Host ("Read-only extraction: abaqus python `""+(Join-Path $root 'extract_static.py')+"`" `""+(Join-Path $dest "$job.odb")+"`" `""+(Join-Path $dest 'extracted')+"`"")
 }
} finally {Pop-Location}


