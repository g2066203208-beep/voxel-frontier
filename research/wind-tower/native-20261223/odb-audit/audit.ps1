param([Parameter(Mandatory=$true)][string]$ODB)
$ErrorActionPreference='Stop'
$file=Get-Item -LiteralPath $ODB
if($file.FullName -notlike 'D:\WT52\*.odb' -or $file.LinkType){throw 'Expected local WT52 result'}
Set-Location -LiteralPath $file.DirectoryName
$env:TEMP=(Get-Item -LiteralPath '.\scratch').FullName
$env:TMP=$env:TEMP
if(Test-Path -LiteralPath 'audit_v1'){throw 'Existing audit folder. Retain it and review before retrying.'}
abaqus python "$PSScriptRoot\audit_odb.py" $file.Name > audit.log 2>&1
if($LASTEXITCODE -ne 0 -or !(Test-Path audit_v1\verified.json)){throw 'See audit.log'}
abaqus cae "noGUI=$PSScriptRoot\audit_fig.py" -- $file.Name > audit_fig.log 2>&1
if($LASTEXITCODE -ne 0){throw 'See audit_fig.log'}
& D:\WT52\Pair20261220\runtime\python.exe -B "$PSScriptRoot\audit_pack.py" $file.Name
if($LASTEXITCODE -ne 0){throw 'Packaging failed. Keep source.'}

