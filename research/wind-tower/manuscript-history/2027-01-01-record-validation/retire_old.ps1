# Explicit allow-list for the previously extracted, verified legacy calculations.
param([Parameter(Mandatory)][ValidatePattern('^[0-9a-f]{40}$')][string]$ArchiveCommit,[switch]$Apply)
$ErrorActionPreference='Stop'
$work='D:\WT52\J31\HV'
$root='D:\WT52\J31'
if($PSScriptRoot -ne $work -or (Get-Location).Path -ne $work){throw 'Wrong directory'}
foreach($folder in @('D:\WT52',$root,$work,($work+'\parts'),($work+'\saved'))){
 if((Resolve-Path -LiteralPath $folder).Path -ne $folder -or ((Get-Item -LiteralPath $folder).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw 'Path verification failed'}
}
$guard=Get-Content -Raw -LiteralPath 'old_guard.json' | ConvertFrom-Json
$stored=Get-Content -Raw -LiteralPath 'preserved_old.json' | ConvertFrom-Json
$names=@('G324','G624','C96B','R4B','I4B')
if($guard.jobs.Count -ne 5 -or $stored.receipts.Count -ne 15 -or (Test-Path -LiteralPath 'retired_old.json')){throw 'Receipt check'}
$targets=@()
function Confirm-ExactLegacyFile([string]$File,[int64]$Length,[string]$Digest){
 if((Resolve-Path -LiteralPath $File).Path -ne $File){throw 'Unexpected path'}
 $item=Get-Item -LiteralPath $File
 if($item.PSIsContainer -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -or $item.Length -ne $Length){throw 'File check'}
 if((Get-FileHash -LiteralPath $File -Algorithm SHA256).Hash -ne $Digest){throw 'Digest mismatch'}
}
foreach($k in $names){
 $dir=Join-Path $root $k
 if((Resolve-Path -LiteralPath $dir).Path -ne $dir -or ((Get-Item -LiteralPath $dir).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw 'Parent check'}
 $f=Join-Path $dir 'run.odb'
 $r=@($guard.jobs|Where-Object {$_.case -eq $k})
 if($r.Count -ne 1 -or -not $r[0].verified -or (Test-Path -LiteralPath (Join-Path $dir 'run.lck'))){throw 'Unverified or locked'}
 $r=$r[0]
 $ev=Get-Content -LiteralPath (Join-Path $root ($k+'_run.json')) -Raw|ConvertFrom-Json
 if(-not $ev.passed -or $ev.deck -ne $r.input_sha256 -or $ev.analysis_errors -ne 0 -or $ev.odb_bytes -ne $r.odb_bytes){throw 'Missing native evidence'}
 foreach($src in $r.sources){
  $rr=@($stored.receipts|Where-Object {$_.name -eq $src})
  if($rr.Count -ne 1 -or -not $rr[0].verified){throw 'Unverified transfer'}
  $path=if($src.EndsWith('.npz')){Join-Path $root $src}else{Join-Path ($work+'\saved') $src}
  Confirm-ExactLegacyFile $path $rr[0].bytes $rr[0].sha256
 }
 Confirm-ExactLegacyFile $f $r.odb_bytes $r.odb_sha256
 $targets+=[PSCustomObject][ordered]@{case=$k;name='run.odb';length=$r.odb_bytes;sha256=$r.odb_sha256}
}
$pieces=@()
foreach($r in $stored.receipts){
 if($r.parts.Count -gt 1){
  foreach($p in $r.parts){
   if($p.name -notmatch '^(I4B_local\.npz|(G324|G624|C96B)_(assets|states)\.zip)\.00[12]$'){throw 'Unexpected part'}
   Confirm-ExactLegacyFile (Join-Path ($work+'\parts') $p.name) $p.bytes $p.sha256
   $pieces+=$p
  }
 }
}
if($pieces.Count -ne 10){throw 'Incorrect piece count'}
$record=[ordered]@{archive=$ArchiveCommit;odb=$targets;verified_extra_transfer_parts=$pieces;odb_bytes=($targets|Measure-Object -Property length -Sum).Sum;part_bytes=($pieces|Measure-Object -Property bytes -Sum).Sum}
if($record.odb_bytes -ne 10597365428 -or $record.part_bytes -ne 774921469){throw 'Independent size sum'}
if($Apply){
 foreach($t in $targets){
  $dir=Join-Path $root $t.case
  $path=Join-Path $dir 'run.odb'
  if($t.case -notin $names -or (Test-Path -LiteralPath (Join-Path $dir 'run.lck')) -or (Resolve-Path -LiteralPath $path).Path -ne $path){throw 'Final path'}
  Remove-Item -LiteralPath $path
  if(Test-Path -LiteralPath $path){throw 'Removal not confirmed'}
 }
 foreach($p in $pieces){
  $path=Join-Path ($work+'\parts') $p.name
  Remove-Item -LiteralPath $path
  if(Test-Path -LiteralPath $path){throw 'Part cleanup failed'}
 }
 $record.removed=$true
 $record|ConvertTo-Json -Depth 9|Set-Content -LiteralPath 'retired_old.json' -Encoding utf8
}
Write-Output "$($targets.Count) old databases / $($record.odb_bytes) bytes and $($record.part_bytes) bytes of transfer parts"
