param([Parameter(Mandatory)][ValidatePattern('^NEW21_I8R_R0[1-7]_A100$')][string]$Key)
$ErrorActionPreference='Stop'
$root='D:\WT52\I8R\NEW21_pilot_20261226'
if($PSScriptRoot -ne "$root\batch" -or (Test-Path "$root/PAUSE_EQ")){throw 'paused or root mismatch'}
$dir=Get-Item -LiteralPath "$root\$Key"
if($dir.LinkType -or $dir.Parent.LinkType -or $dir.FullName -ne "$root\$Key" -or (Test-Path "$dir/run.lck") -or (Test-Path "$dir/run_dc.lck")){throw 'path or lock'}
Set-Location -LiteralPath $dir.FullName
function Read-DataFile($Name){Get-Content -Raw -LiteralPath $Name |ConvertFrom-Json}
function Test-ConfirmedFile($Name,$Expected){
    $f=Get-Item -LiteralPath $Name
    if($f.LinkType -or $f.PSIsContainer -or $f.DirectoryName -ne $dir.FullName -or (Get-FileHash -LiteralPath $f.FullName).Hash -ne $Expected){throw "local hash $Name"}
}
if(Test-Path released.json){Get-Content released.json -Raw;return}
$rv=Read-DataFile remote_verified.json;$fr=Read-DataFile fields_remote.json;$link=Read-DataFile github_verified.json
$lv=Read-DataFile local_archives.json;$lf=Read-DataFile field_receipt.json;$r=Read-DataFile pilot_results.json
if($r.case -ne $Key -or $rv.case_id -ne $Key -or $fr.case_id -ne $Key -or $rv.parent -ne '1KLYhKJuToivCLSHH_hEKr1tAwegO422w' -or $fr.parent -ne $rv.parent -or $link.key -ne $Key -or $link.issue -notmatch '^https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-\d+$'){throw 'receipt identity'}
if((Test-Path run.lck) -or !(Select-String run.sta -Pattern 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' -Quiet) -or !(Select-String solve_console.log -Pattern 'Abaqus JOB run COMPLETED' -Quiet) -or !(Select-String run_dc.dat -Pattern 'ANALYSIS DATACHECK COMPLETE' -Quiet)){throw 'completion'}
if($fr.critical.sha256 -ne $lf.sha256 -or $lf.source_odb -ne $r.odb_sha256 -or $lf.inp -ne $r.inp_sha256 -or $lf.key -ne $Key -or $rv.archives.Count -ne 2 -or $lv.Count -ne 2){throw 'missing fields'}
Test-ConfirmedFile 'run.inp' $r.inp_sha256
Test-ConfirmedFile 'run.odb' $r.odb_sha256
$remote=@($rv.archives)+@($fr.critical)
$local=@($lv)+@($lf)
$names=@("$($Key)_pilot.zip","$($Key)_joint.zip","$($Key)_fields.zip")
foreach($i in 0,1,2){
    $a=$remote[$i];$b=$local[$i]
    if($a.sha256 -ne $b.sha256 -or $a.parts.Count -ne $b.parts.Count -or !$a.parts.Count){throw 'archive mismatch'}
    if($i -lt 2 -and ($a.name -ne $names[$i] -or $b.name -ne $names[$i])){throw 'part ID'}
    Test-ConfirmedFile $names[$i] $b.sha256
    $sum=0
    for($j=0;$j -lt $b.parts.Count;$j++){
        $p=$a.parts[$j];$q=$b.parts[$j]
        if(!$p.id -or $p.name -ne $q.name -or $p.name -notmatch ('^'+[regex]::Escape($names[$i])+'(\.\d{3})?$') -or $p.bytes -ne $q.bytes -or $p.sha256 -ne $q.sha256){throw 'part receipt'}
        Test-ConfirmedFile $q.name $q.sha256
        $sum+=$q.bytes
    }
    if($sum -ne $b.bytes){throw 'byte count'}
}
$removals=@()
foreach($n in 'run_dc.odb','run.sim','run.odb'){
    $path="$($dir.FullName)\$n"
    if(!(Test-Path -LiteralPath $path)){continue}
    $f=Get-Item -LiteralPath $path
    if($f.LinkType -or $f.PSIsContainer -or $f.FullName -ne "$root\$Key\$n" -or (Test-Path run.lck) -or (Test-Path "$root/PAUSE_EQ")){throw 'preserve files'}
    $entry=[ordered]@{name=$n;bytes=$f.Length;sha256=$(if($n -eq 'run.odb'){$r.odb_sha256}else{(Get-FileHash -LiteralPath $path).Hash})}
    $entry |ConvertTo-Json -Compress |Add-Content release_plan.log
    Remove-Item -LiteralPath $path -ErrorAction Stop
    $removals+=$entry
}
[ordered]@{key=$Key;released_at=(Get-Date -Format o);removed=$removals;freed_bytes=($removals|ForEach-Object { $_.bytes }|Measure-Object -Sum).Sum;odb_retained=$false;archive_scope='verified inputs, histories, native logs, joint controls and selected field snapshots; not every ODB frame'}|ConvertTo-Json -Depth 4|Set-Content released.json
Get-Content released.json -Raw
