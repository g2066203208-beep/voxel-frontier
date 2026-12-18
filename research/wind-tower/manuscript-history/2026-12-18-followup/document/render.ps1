param([string]$file)
$ErrorActionPreference='Stop'
$src = (Resolve-Path -LiteralPath $file).Path
$pdf = [IO.Path]::ChangeExtension($src,'pdf')
$app = New-Object -ComObject KWPS.Application
$close=($app.Documents.Count -eq 0 -and !$app.Visible)
try {
$doc=$app.Documents.Open($src,$false,$true,$false)
$doc.Repaginate()
$doc.ExportAsFixedFormat($pdf,17)
Get-Item -LiteralPath $pdf | Select-Object Name,Length
}
finally {
if($doc){$doc.Close(0)}
if($close -and $app.Documents.Count -eq 0){$app.Quit()}
}
