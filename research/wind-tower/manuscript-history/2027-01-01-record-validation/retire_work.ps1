[CmdletBinding()]
param([Parameter(Mandatory)][ValidateSet('B90','S90','AW90','T90','RA9','IA9','RB9','IB9')][string]$Case,[switch]$Execute)
$ErrorActionPreference='Stop'
$basePath=(Resolve-Path -LiteralPath $PSScriptRoot).Path.TrimEnd('\')
if($basePath -ne 'D:\WT52\J31\HV'){throw 'Only the designated study workspace'}
$jobPath=(Resolve-Path -LiteralPath (Join-Path $basePath $Case)).Path
if($jobPath -ne (Join-Path $basePath $Case) -or ((Get-Item -LiteralPath $jobPath).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw 'Invalid path'}
function Get-VerificationRecord([string]$RelativeName){
 return (Get-Content -LiteralPath (Join-Path $basePath $RelativeName) -Raw -Encoding UTF8|ConvertFrom-Json)
}
function Test-ArtifactHash([string]$Rel,[string]$ExpectedHash){
 if($ExpectedHash.Length -ne 64){throw "Hash not supplied for $Rel"}
 $full=(Resolve-Path -LiteralPath (Join-Path $basePath $Rel)).Path
 if(!(($full).StartsWith(($basePath+'\'),[StringComparison]::OrdinalIgnoreCase))){throw 'path'}
 if((Get-FileHash -LiteralPath $full -Algorithm SHA256).Hash -ne $ExpectedHash){throw "Hash mismatch on $Rel"}
}
$a=Get-VerificationRecord ($Case+'_run.json')
$d=Get-VerificationRecord ($Case+'_run_dc.json')
$b=Get-VerificationRecord ($Case+'_extract/receipt.json')
$j=Get-VerificationRecord ($Case+'_modes/proof.json')
$q=Get-VerificationRecord ($Case+'_quality.json')
$archive=Get-VerificationRecord ('stored/WT52_'+$Case+'_native.json')
if(!$a.passed -or !$d.passed -or !$a.dat_sta_markers -or !$a.log_marker -or $a.native.rc -ne 0 -or !$b.read_only -or !$q.ok -or $j.odb_sha256 -ne $b.odb_sha256 -or $b.code -ne $Case -or $b.odb_bytes -ne $a.odb_bytes){throw 'Native validation incomplete'}
if($archive.name -ne ('WT52_'+$Case+'_native.zip') -or !$archive.private){throw 'Missing archive'}
if((Test-Path -LiteralPath (Join-Path $jobPath 'run.lck')) -or (Test-Path -LiteralPath (Join-Path $jobPath 'run_dc.lck'))){throw 'Job active'}
foreach($job in 'run','run_dc'){
 $meta=if($job -eq 'run'){$a}else{$d}
 foreach($entry in $meta.sha256.PSObject.Properties){
  if(@('dat','msg','log','sta') -notcontains $entry.Name){throw 'Unexpected log type'}
  Test-ArtifactHash ($Case+'/'+$job+'.'+$entry.Name) $entry.Value
 }
 if(!(Test-Path -LiteralPath (Join-Path $basePath ($Case+'_'+$job+'_logs.zip')))){throw 'Preserve logs'}
}
Test-ArtifactHash ($Case+'/run.inp') $b.deck
Test-ArtifactHash ($Case+'/run.odb') $b.odb_sha256
Test-ArtifactHash ('stored/'+$archive.name) $archive.sha256
$rows=[Collections.Generic.List[object]]::new()
foreach($leaf in @('run.stt','run.mdl','run_dc.stt','run_dc.mdl','run.sim')){
 $f=Get-Item -LiteralPath (Join-Path $jobPath $leaf)
 if($f.DirectoryName -ne $jobPath -or $f.Name -ne $leaf -or $f.PSIsContainer -or ($f.Attributes -band [IO.FileAttributes]::ReparsePoint)){throw 'Scope'}
 $rows.Add([pscustomobject]@{case=$Case;file=$leaf;bytes=$f.Length;deck=$b.deck;preserved_odb_sha256=$b.odb_sha256;preserved_archive=$archive.sha256;reason='Completed and archived. No continuation or restart required. Retain input, both ODBs, logs and all extracted fields.'})
}
$total=($rows|Measure-Object -Property bytes -Sum).Sum
Write-Output "Verified $Case, $total bytes"
if($Execute){
 $dest=Join-Path $basePath ('retired_'+$Case+'.csv')
 if(Test-Path -LiteralPath $dest){throw 'Already processed'}
 foreach($e in $rows){
  if($e.file -notin 'run.stt','run.mdl','run_dc.stt','run_dc.mdl','run.sim'){throw 'Not in explicit list'}
  $full=(Resolve-Path -LiteralPath (Join-Path $jobPath $e.file)).Path
  if((Split-Path -LiteralPath $full) -ne $jobPath -or (Get-Item -LiteralPath $full).Length -ne $e.bytes -or (Test-Path -LiteralPath (Join-Path $jobPath 'run.lck'))){throw 'File changed'}
  Remove-Item -LiteralPath $full -ErrorAction Stop
  $e|Export-Csv -LiteralPath $dest -Append -Encoding utf8 -NoTypeInformation
 }
 if((Import-Csv -LiteralPath $dest).Count -ne 5){throw 'Receipt mismatch'}
 Write-Output "Retired unused analysis work files in $Case"
}