param([switch]$Watch)
$ErrorActionPreference='Stop'
$base='D:\WT52\FE21'
$dir="$base\ODB_Archive_20261226"
if($PSScriptRoot -ne 'D:\WT52\I8R\NEW21_pilot_20261226\batch'){throw 'wrong path'}
$env:TEMP=$dir;$env:TMP=$dir
$lock=[IO.File]::Open("$dir\release.lock",'OpenOrCreate','ReadWrite','None')
try{
do{
 if(Test-Path "$PSScriptRoot\..\PAUSE_EQ"){return}
 $receipts=@(Get-Content -LiteralPath "$dir\receipts.jsonl"|ConvertFrom-Json)
 foreach($r in $receipts){
   if($r.case -notin 'R','R/savedF','R120','A','A120','B','B120','H120'){throw 'unknown case'}
   $path=([IO.Path]::GetFullPath("$base\$($r.case)\cont.odb"))
   $zip=[IO.Path]::GetFullPath($r.zip)
   if($zip -ne "$dir\FE21_$($r.case.Replace('/','_'))_cont.zip" -or $path -ne $r.odb -or $r.source -ne "$($r.case)/cont.odb" -or $r.source -ne $r.member -or $r.zip_crc_ok -ne $true -or $r.verified -ne $true -or $r.member_sha256 -ne $r.source_sha256 -or $r.member_bytes -ne $r.source_bytes -or $r.bytes -ne $r.source_bytes){throw "receipt $path $zip"}
   if(!(Test-Path -LiteralPath $path)){continue}
   $f=Get-Item -LiteralPath $path;$z=Get-Item -LiteralPath $zip
   if($f.LinkType -or $z.LinkType -or $z.Directory.LinkType -or $f.Directory.LinkType -or $f.Directory.Parent.LinkType -or (Get-Item -LiteralPath $base).LinkType -or $z.Length -ne $r.zip_bytes -or $f.Length -ne $r.source_bytes){throw 'path/size'}
   if((Get-FileHash -LiteralPath $path).Hash -ne $r.source_sha256 -or (Get-FileHash -LiteralPath $zip).Hash -ne $r.zip_sha256){throw 'checksum'}
   if((Test-Path "$PSScriptRoot\..\PAUSE_EQ") -or (Get-ChildItem -LiteralPath $f.Directory.FullName -Filter '*.lck')){return}
   $item=[ordered]@{time=(Get-Date -Format o);source=$r.source;original_bytes=$f.Length;zip_bytes=$z.Length;sha256=$r.source_sha256;zip_sha256=$r.zip_sha256;archive=$r.archive;net_bytes=$f.Length-$z.Length}
   Remove-Item -LiteralPath $path -ErrorAction Stop
   $item|ConvertTo-Json -Compress|Add-Content -LiteralPath "$dir\released.jsonl"
   Write-Output $item.source
 }
 if(!$Watch -or $receipts.Count -eq 8){return}
 if((Get-Date) -gt [datetime]'2026-12-26T21:00:00'){throw 'timeout'}
 Start-Sleep -Seconds 20
}while($true)
}finally{$lock.Dispose()}