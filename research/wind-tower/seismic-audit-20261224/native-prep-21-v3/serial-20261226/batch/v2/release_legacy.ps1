param([Parameter(Mandatory)][ValidateSet('I8R_EQ05_A100','I8R_EQ05_IR120')][string]$Key)
$ErrorActionPreference='Stop'
$root='D:\WT52\I8R'
$dir="$root\$Key"
$old="$root\legacy_EQ05_extract"
if($PSScriptRoot -ne "$root\NEW21_pilot_20261226\batch" -or (Test-Path "$PSScriptRoot/../PAUSE_EQ")){throw 'root/pause'}
if(Test-Path "$PSScriptRoot/$($Key)_released.json"){return}
foreach($d in $root,$dir,$old,"$old\$Key",$PSScriptRoot){if((Get-Item -LiteralPath $d).LinkType){throw 'linked directory'}}
function Test-CaseHash($path,$h){
 $f=Get-Item -LiteralPath $path
 if($f.LinkType -or $f.PSIsContainer -or $f.FullName -ne $path -or $h -notmatch '^[a-f0-9]{64}$' -or (Get-FileHash -LiteralPath $path).Hash -ne $h){throw "integrity $path"}
}
$r=Get-Content "$PSScriptRoot/$($Key)_remote.json" -Raw|ConvertFrom-Json
$l=Get-Content "$old/$($Key)_receipt.json" -Raw |ConvertFrom-Json
$a=Get-Content "$old/$Key/audit.json" -Raw|ConvertFrom-Json
$g=Get-Content "$PSScriptRoot/$($Key)_git.json" -Raw|ConvertFrom-Json
if($r.parent -ne '1KLYhKJuToivCLSHH_hEKr1tAwegO422w' -or $r.key -ne $Key -or $l.key -ne $Key -or $a.case -ne $Key -or !$a.verified -or !$r.remote_verified -or !$l.local_verified -or $r.sha256 -ne $l.sha256 -or $r.audit_sha256 -ne $l.audit_sha256 -or $r.odb_sha256 -ne $a.odb_sha256 -or $l.odb_sha256 -ne $a.odb_sha256 -or $l.deck_sha256 -ne $a.deck_sha256 -or $l.verified_members -lt 30 -or $g.key -ne $Key -or $g.issue -notmatch '^https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-\d+$'){throw 'insufficient evidence'}
if($l.archive -ne "$($Key)_legacy.zip" -or $l.parts.Count -ne $r.parts.Count -or !$l.parts.Count){throw 'parts'}
Test-CaseHash "$old\$Key\audit.json" $r.audit_sha256
Test-CaseHash "$old\$($l.archive)" $r.sha256
$sum=0
for($j=0;$j -lt $l.parts.Count;$j++){
 $p=$r.parts[$j];$q=$l.parts[$j]
 if($p.name -ne $q.name -or !$p.id -or $p.name -notmatch ('^'+$Key+'_legacy\.zip\.\d{3}$') -or $p.bytes -ne $q.bytes -or $p.sha256 -ne $q.sha256){throw 'volume'}
 Test-CaseHash "$old\$($q.name)" $q.sha256
 $sum+=$q.bytes
}
if($sum -ne $l.bytes -or !(Select-String "$dir/run.sta" -Pattern 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' -Quiet) -or !(Select-String "$dir/solve.txt" -Pattern 'Abaqus JOB run COMPLETED' -Quiet)){throw 'size or native completion'}
Test-CaseHash "$dir\run.inp" $a.deck_sha256
Test-CaseHash "$dir\run.odb" $a.odb_sha256
$items=@()
foreach($n in 'run.sim','run.odb'){
 $path="$dir\$n"
 $f=Get-Item -LiteralPath $path
 if($f.LinkType -or $f.PSIsContainer -or $f.FullName -ne $path -or (Get-ChildItem -LiteralPath $dir -Filter '*.lck') -or (Test-Path "$PSScriptRoot/../PAUSE_EQ")){throw 'path/lock/pause'}
 $entry=[pscustomobject]@{name=$n;bytes=$f.Length;sha256=$(if($n -eq 'run.odb'){$a.odb_sha256}else{(Get-FileHash -LiteralPath $path).Hash})}
 $entry|ConvertTo-Json -Compress|Add-Content "$PSScriptRoot/$($Key)_plan.log"
 Remove-Item -LiteralPath $path
 $items+=$entry
}
[ordered]@{key=$Key;time=(Get-Date -Format o);removed=$items;freed_bytes=($items |Measure-Object -Sum bytes).Sum;issue=$g.issue;archive=$l.archive;sha256=$l.sha256}|ConvertTo-Json -Depth 4|Set-Content "$PSScriptRoot/$($Key)_released.json"
Get-Content "$PSScriptRoot/$($Key)_released.json" -Raw