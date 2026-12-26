$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$env:TEMP="$pwd\scratch";$env:TMP=$env:TEMP
& python -B -X utf8 combine.py
if ($LASTEXITCODE -ne 0){throw 'review inputs'}