$ErrorActionPreference='Stop'
$base='D:\WT52'
$here=$PSScriptRoot
if($here -ne 'D:\WT52\I8R\NEW21_pilot_20261226\batch'){throw 'wrong directory'}
Set-Location -LiteralPath $base
function Confirm-PlainFile([string]$Path) {
 $f=Get-Item -LiteralPath $Path
 if($f.PSIsContainer -or $f.FullName -ne $Path -or !$f.FullName.StartsWith("D:\WT52\")){throw $Path}
 $dir=$f.Directory
 while($dir.FullName -ne $base){if($dir.LinkType -or !$dir.FullName.StartsWith("D:\WT52\")){throw $Path};$dir=$dir.Parent}
 if($f.LinkType){throw $Path}
}
function Remove-VerifiedODB([string]$Target,[string]$Evidence,[string]$Rule,[string]$Hash){
 Confirm-PlainFile $Target
 $f=Get-Item -LiteralPath $Target
 if($f.Extension -ne '.odb' -or $f.FullName -match '\\repo\\|\\source-git\\|\\NEW21_pilot_' -or (Get-ChildItem -LiteralPath $f.DirectoryName -File -Filter '*.lck')){throw $Target}
 if((Get-FileHash -LiteralPath $Target).Hash -ne $Hash){throw 'checksum'}
 $s=[IO.File]::Open($Target,'Open','Read','None');$s.Dispose()
 $entry=[ordered]@{name=$Target.Substring(8);bytes=$f.Length;sha256=$Hash;proof=$Evidence;basis=$Rule;at=(Get-Date -Format o)}
 $entry|ConvertTo-Json -Compress |Add-Content "$here\retire_plan.jsonl"
 Remove-Item -LiteralPath $Target
 if(Test-Path -LiteralPath $Target){throw 'file still present'}
 $entry|ConvertTo-Json -Compress |Add-Content "$here\retired.jsonl"
}
foreach($row in (Get-Content "$here\pt52_recoverable.json" -Raw|ConvertFrom-Json).rows){
 if(!(Test-Path -LiteralPath $row.odb)){continue}
 if($row.odb -notmatch '^D:\\WT52\\pt52\\(native\\)?[A-Za-z0-9]+\\(run|solve)\.odb$' -or !$row.recoverable -or !$row.zip_crc_ok -or !$row.historical_archive_sha256_match -or $row.member_sha256 -ne $row.sha256 -or $row.manifest_sha256 -ne $row.sha256){throw 'zip proof'}
 Confirm-PlainFile $row.zip
 if((Get-FileHash -LiteralPath $row.zip).Hash -ne $row.zip_sha256){throw 'zip changed'}
 Remove-VerifiedODB $row.odb ((Split-Path $row.zip -Leaf)+'/'+$row.member) 'exact archived file' $row.sha256
}
foreach($f in 'B','R','B120','H120','R120'){
 $from="$base\FE21\$f\run.odb";if(!(Test-Path $from)){continue}
 $to=if($f.EndsWith('120')){"$base\FE21\A120\run.odb"}else{"$base\FE21\A\run.odb"}
 Confirm-PlainFile $to
 Remove-VerifiedODB $from $to.Substring(8) 'identical retained file' (Get-FileHash -LiteralPath $to).Hash
}
foreach($k in 'B100','B120','R100','R120'){
 $from="$base\Joint18\$k\run.odb";if(!(Test-Path $from)){continue}
 $to="$base\Pair20261220\repo\research\wind-tower\manuscript-history\2026-12-20-multispeed\new21\interface18\$k\run.odb"
 Confirm-PlainFile $to
 if((Get-FileHash $from).Hash -eq (Get-FileHash $to).Hash){Remove-VerifiedODB $from $to.Substring(8) 'identical retained file' (Get-FileHash $to).Hash}
}
$dc=Get-ChildItem I7R6/EQ*/check.odb,I8R/I8R_EQ05*/check.odb,W98/screen/*/run_dc.odb,W98/static/*/*/*CHECK.odb,W98/static/strain/DMP/*/*CHECK.odb,A100_OneClick/A100_DC.odb,IR120_TCU068/IR120_DC.odb -File -ErrorAction SilentlyContinue
foreach($file in $dc){
 if($file.Name -notin 'check.odb','run_dc.odb','A100_CHECK.odb','IR120_CHECK.odb','A100_DC.odb','IR120_DC.odb'){continue}
 $dat=[IO.Path]::ChangeExtension($file.FullName,'.dat')
 if((Test-Path $dat) -and (Select-String -LiteralPath $dat -Pattern 'ANALYSIS DATACHECK COMPLETE' -Quiet) -and !(Select-String -LiteralPath $dat -Pattern '^\s*\*\*\*ERROR' -Quiet)){
 Remove-VerifiedODB $file.FullName $dat.Substring(8) 'Data Check only, native log retained' (Get-FileHash -LiteralPath $file.FullName).Hash
 }
}
Get-Content "$here\retired.jsonl"|ForEach-Object{$_|ConvertFrom-Json}|Measure-Object bytes -Sum

