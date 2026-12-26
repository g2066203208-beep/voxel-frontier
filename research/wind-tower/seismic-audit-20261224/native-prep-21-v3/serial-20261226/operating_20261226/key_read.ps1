$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$env:TMP="$pwd\scratch";$env:TEMP=$env:TMP
if(Test-Path ../PAUSE_EQ){throw 'paused'}
& abaqus python key_native.py
if ($LASTEXITCODE){throw 'reader error'}
