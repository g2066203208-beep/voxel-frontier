# Only byte-verified temporary transport copies, never original results.
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
$base='D:\WT52\J31\HV'
if ((Resolve-Path -LiteralPath $PSScriptRoot).Path -ne $base) {throw 'Unexpected work area'}
Set-Location -LiteralPath $base
$target=Get-Item -LiteralPath 'stored\WT52_A90_native.zip'
if ($target.FullName -ne 'D:\WT52\J31\HV\stored\WT52_A90_native.zip' -or ($target.Attributes -band [IO.FileAttributes]::ReparsePoint)) {throw 'Original'}
$stamp='daa7ed0fd359dff992b2ccc99f330f2516de562ffc5739b113ae678e0b1b851c'
if ((Get-FileHash -LiteralPath $target.FullName -Algorithm SHA256).Hash -ne $stamp) {throw 'Original differs'}
if ((Test-Path -LiteralPath 'pruned_transfer.json') -or ((Get-Item -LiteralPath 'parts').Attributes -band [IO.FileAttributes]::ReparsePoint)) {throw 'Unexpected state'}
$items=@()
foreach ($m in @('parts\WT52_A90_native.zip.json','parts\WT52_A90_native.zip.32MB.json')) {
 $g=Get-Content -Raw -LiteralPath $m | ConvertFrom-Json
 if ($g.sha256 -ne $stamp -or $g.total -ne 476571033 -or $g.source -ne 'stored/WT52_A90_native.zip') {throw 'Manifest'}
 $combined=[Security.Cryptography.IncrementalHash]::CreateHash([Security.Cryptography.HashAlgorithmName]::SHA256)
 foreach ($p in $g.parts) {
  $f=Get-Item -LiteralPath $p.path
  if ($f.DirectoryName -ne 'D:\WT52\J31\HV\parts' -or $f.Name -notmatch '^WT52_A90_native\.zip(\.32MB)?\.\d\d\d$' -or ($f.Attributes -band [IO.FileAttributes]::ReparsePoint) -or $f.Length -ne $p.bytes) {throw 'Part path or length'}
  $data=[IO.File]::ReadAllBytes($f.FullName)
  if ([Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($data)) -ne $p.sha256) {throw 'Part digest'}
  $combined.AppendData($data)
  $items+=@($f)
 }
 if ([Convert]::ToHexString($combined.GetHashAndReset()) -ne $stamp) {throw 'Reassembly'}
 $combined.Dispose()
}
if (($items.FullName|Sort-Object -Unique).Count -ne 20 -or ($items | Measure-Object Length -Sum).Sum -ne 953142066) {throw 'Counts'}
$log=[ordered]@{archive_sha256=$stamp;archive_bytes=$target.Length;deleted_copy_bytes=953142066;verified_files=$items.Name;at=(Get-Date -Format s)}
foreach ($f in $items) {Remove-Item -LiteralPath $f.FullName -ErrorAction Stop}
if (-not (Test-Path -LiteralPath 'stored\WT52_A90_native.zip') -or -not(Test-Path -LiteralPath 'A90\run.odb')) {throw 'Preserved sources'}
$log| ConvertTo-Json -Depth 3 | Set-Content -LiteralPath 'pruned_transfer.json' -Encoding utf8
'Verified 20 transport parts at two split sizes. Removed 953142066 bytes, preserved verified archive and ODB.'