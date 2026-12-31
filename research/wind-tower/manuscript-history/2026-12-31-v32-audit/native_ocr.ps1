# Windows PowerShell 5.1, using installed en-US and zh-Hans-CN OCR models.
# Run in an isolated work directory after prepare_ocr.py
param([int]$Limit=0)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null=[Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType=WindowsRuntime]
$null=[Windows.Media.Ocr.OcrResult, Windows.Foundation, ContentType=WindowsRuntime]
$null=[Windows.Globalization.Language, Windows.Foundation, ContentType=WindowsRuntime]
$null=[Windows.Storage.StorageFile,Windows.Storage,ContentType=WindowsRuntime]
$null=[Windows.Storage.Streams.IRandomAccessStreamWithContentType,Windows.Storage.Streams,ContentType=WindowsRuntime]
$null=[Windows.Graphics.Imaging.BitmapDecoder,Windows.Graphics.Imaging,ContentType=WindowsRuntime]
$null=[Windows.Graphics.Imaging.SoftwareBitmap,Windows.Graphics.Imaging,ContentType=WindowsRuntime]
$script:awaitOperation=[System.WindowsRuntimeSystemExtensions].GetMethods() |
    Where-Object { $_.Name -eq 'AsTask' -and $_.IsGenericMethod -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation' + [char]96 + '1' } |
    Select-Object -First 1
function Receive-OcrOperation($operation,[Type]$type) {
    $op=$script:awaitOperation.MakeGenericMethod($type).Invoke($null,@($operation))
    $op.Wait()
    $op.Result
}
$models=@{}
foreach ($lang in @('en-US','zh-Hans-CN')) {
    $language=[Windows.Globalization.Language]::new($lang)
    $models[$lang]=[Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage($language)
    if ($null -eq $models[$lang]) { throw "Local OCR language unavailable" }
}
$work=(Resolve-Path -LiteralPath '.\ocr_private').Path
$records=Import-Csv -LiteralPath '.\ocr_index.csv' -Encoding UTF8
$i=0
foreach ($record in $records) {
    $id=$record.local_id
    if ($id -notmatch '^[a-f0-9]{16}_[0-9]{4}$') {throw "Invalid local ID"}
    $png=Join-Path $work ($id+'.png')
    $txt=Join-Path $work ($id+'.txt')
    if (-not (Test-Path -LiteralPath $txt)) {
        $item=Receive-OcrOperation ([Windows.Storage.StorageFile]::GetFileFromPathAsync($png)) ([Windows.Storage.StorageFile])
        $stream=Receive-OcrOperation ($item.OpenReadAsync()) ([Windows.Storage.Streams.IRandomAccessStreamWithContentType])
        try {
            $reader=Receive-OcrOperation ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
            $bitmap=Receive-OcrOperation ($reader.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
            try {
                $result=Receive-OcrOperation ($models[$record.language].RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
                [System.IO.File]::WriteAllText($txt,$result.Text,[Text.UTF8Encoding]::new($false))
            } finally { $bitmap.Dispose() }
        } finally { $stream.Dispose() }
    }
    $i++
    if ($i % 15 -eq 0) { Write-Output $i }
    if ($Limit -gt 0 -and $i -ge $Limit) { break }
}
Write-Output "Scanned $i"
