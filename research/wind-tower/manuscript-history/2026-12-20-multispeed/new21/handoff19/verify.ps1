# Windows PowerShell 5.1 or PowerShell 7. Read-only. No network or solver calls.
$ErrorActionPreference='Stop'
$folder=[IO.Path]::GetFullPath($PSScriptRoot)
$files=@(Import-Csv -LiteralPath (Join-Path $folder 'SHA256.csv') -Encoding UTF8)
if ($files.Count -ne 23) { throw "Unexpected file count" }
foreach ($item in $files) {
    $path=[IO.Path]::GetFullPath((Join-Path $folder $item.file))
    if (-not $path.StartsWith(($folder+[IO.Path]::DirectorySeparatorChar),[StringComparison]::OrdinalIgnoreCase)) { throw "Invalid path" }
    if ((Get-Item -LiteralPath $path).Length -ne [long]$item.size -or (Get-FileHash -Algorithm SHA256 -LiteralPath $path).Hash -ne $item.sha256) {throw "File changed: $($item.file)"}
}
$expected=@{'boundary.csv'=1152;'nodes.csv'=22800;'constraints.csv'=1080;'probes.csv'=4;'Evidence/equilibria.csv'=12;'Evidence/checks.csv'=12;'Evidence/ring.csv'=768;'Evidence/sensitivity.csv'=14}
foreach($file in $expected.Keys) {
    if (@(Import-Csv -LiteralPath (Join-Path $folder $file) -Encoding UTF8).Count -ne $expected[$file]) {throw "Unexpected rows: $file"}
}
$rows=Import-Csv -LiteralPath (Join-Path $folder 'Evidence/equilibria.csv') -Encoding UTF8
$stress=@{}
foreach ($row in $rows) {
    if($row.step -eq 'G') {$stress[$row.case]=[double]::Parse($row.outer138_MPa,[Globalization.CultureInfo]::InvariantCulture)}
}
$db=$stress['B100']-$stress['B120']
$dr=$stress['R100']-$stress['R120']
if ([Math]::Abs($db-0.516576) -gt 0.0000001 -or [Math]::Abs($dr-0.3563145) -gt 0.0000001) {throw "Stress check failed"}
Write-Output ("OK: {0} payloads, 8 tables, B={1:F6} MPa, R={2:F7} MPa, relative change={3:F2}%" -f $files.Count,$db,$dr,(100*(1-$dr/$db)))
