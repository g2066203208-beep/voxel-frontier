$ErrorActionPreference='Stop'
if($PSScriptRoot -ne 'D:\WT52\I8R\NEW21_pilot_20261226\stage1_20261226'){throw 'scope'}
Set-Location -LiteralPath $PSScriptRoot
if((Get-Item .).LinkType -or (Get-Item ..).LinkType -or (Test-Path basis_released.json) -or (Test-Path ../PAUSE_EQ) -or (Get-ChildItem -Filter *.lck)){throw 'check scope'}
if(!(Select-String reviewed.out -Pattern 'verified native pulse solve' -Quiet) -or !(Select-String check.log -Pattern 'VALIDATED' -Quiet) -or !(Select-String analyse.out -Pattern 'analysis complete' -Quiet)){throw 'incomplete'}
$manifest=Get-Content native_evidence.json -Raw|ConvertFrom-Json
if(!(Test-Path run.odb) -or (Get-FileHash run.odb).Hash -ne $manifest.sha256.'run.odb' -or (Get-FileHash run.inp).Hash -ne $manifest.sha256.'run.inp'){throw 'source'}
foreach($pack in 'report','pulse'){
 $name="stage1_20261226_$pack"
 $r=Get-Content "$($name)_drive.json" -Raw|ConvertFrom-Json
 $h=Get-Content "$name.json" -Raw|ConvertFrom-Json
 if($r.name -ne "$name.zip" -or $r.parent -ne '1KLYhKJuToivCLSHH_hEKr1tAwegO422w' -or !$r.verified -or $r.sha256 -ne $h.sha256 -or (Get-FileHash -LiteralPath "$name.zip").Hash -ne $r.sha256 -or $r.parts.Count -ne $h.parts.Count){throw 'receipt'}
 $sum=0
 for($i=0;$i -lt $r.parts.Count;$i++){
  $p=$r.parts[$i];$local=$h.parts[$i]
  if(!$p.id -or $p.name -notmatch ('^'+$name+'\.zip(\.\d{3})?$') -or $p.name -ne $local.name -or $p.bytes -ne $local.bytes -or $p.sha256 -ne $local.sha256 -or (Get-FileHash -LiteralPath $p.name).Hash -ne $p.sha256){throw 'part'}
  $sum+=$p.bytes
 }
 if($sum -ne $h.bytes){throw 'size'}
}
foreach($src in 'rna_X.npy','rna_Z.npy','stress_X.npy','stress_Z.npy','pulse_native_logs.zip','pulse_history.json'){
 if((Get-FileHash -LiteralPath $src).Hash -ne $r.files.$src){throw $src}
}
$gone=@()
foreach($file in 'run_dc.odb','run.sim','run.odb'){
 $f=Get-Item -LiteralPath $file
 if($f.LinkType -or $f.PSIsContainer -or $f.DirectoryName -ne $PSScriptRoot -or (Test-Path ../PAUSE_EQ) -or (Get-ChildItem -Filter *.lck)){throw 'lock or path'}
 $entry=[pscustomobject]@{name=$file;bytes=$f.Length;sha256=(Get-FileHash -LiteralPath $f.FullName).Hash}
 $entry|ConvertTo-Json -Compress|Add-Content basis_retire.log
 Remove-Item -LiteralPath $f.FullName
 $gone+=$entry
}
[ordered]@{time=(Get-Date -Format o);removed=$gone;freed_bytes=($gone|Measure-Object bytes -Sum).Sum;scope='retain both normalized RNA and signed 119-IP histories plus logs, diagnostics and input. Not an ODB replica.'}|ConvertTo-Json -Depth 4|Set-Content basis_released.json
Get-Content basis_released.json -Raw