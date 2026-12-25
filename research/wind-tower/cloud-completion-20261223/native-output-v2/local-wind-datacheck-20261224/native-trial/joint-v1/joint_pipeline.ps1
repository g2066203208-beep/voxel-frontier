param([Parameter(Mandatory)][ValidatePattern('^U[A-Z0-9_]+_A100$')][string]$Key)
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$d=Get-Item -LiteralPath "$PSScriptRoot/screen/$Key"
if($d.LinkType -or $d.Parent.LinkType -or (Test-Path "$d/run.lck") -or !(Test-Path "$d/local_archive.json")){throw 'not ready'}
$env:TEMP="$d/scratch";$env:TMP=$env:TEMP;$env:PYTHONDONTWRITEBYTECODE='1'
if(!(Test-Path "$d/joint_v1/joint.npz")){
 Set-Location $d
 & abaqus python ../../joint_read.py *> joint_read.log
 if($LASTEXITCODE -or !(Test-Path joint_v1/joint.npz)){throw 'joint read failed'}
 Set-Location $PSScriptRoot
}
if(!(Test-Path "$d/joint_v1/receipt.json") -or !(Test-Path "${Key}_joint.zip")){
 python -B joint_check.py $Key
 if($LASTEXITCODE){throw 'joint audit failed'}
}
Get-FileHash "${Key}_joint.zip"


