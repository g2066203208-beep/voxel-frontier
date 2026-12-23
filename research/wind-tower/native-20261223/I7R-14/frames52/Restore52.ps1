$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
foreach ($row in Import-Csv manifest.csv) {
    $name = $row.file
    if (!(Test-Path -LiteralPath $name)) {
        $parts = @(Import-Csv parts.csv | Where-Object { $_.file.StartsWith("$name.") })
        if (!$parts.Count) { throw "Missing $name" }
        $tmp = "$name.partial"
        $out = [System.IO.File]::OpenWrite((Join-Path $PSScriptRoot $tmp))
        try {
            $out.SetLength(0)
            foreach ($part in $parts) {
                if ((Get-FileHash -LiteralPath $part.file).Hash -ne $part.sha256) { throw $part.file }
                $src = [System.IO.File]::OpenRead((Join-Path $PSScriptRoot $part.file))
                try { $src.CopyTo($out) } finally { $src.Dispose() }
            }
        } finally { $out.Dispose() }
        if ((Get-FileHash -LiteralPath $tmp).Hash -ne $row.sha256) { throw $tmp }
        Rename-Item -LiteralPath $tmp -NewName $name
    }
    if ((Get-FileHash -LiteralPath $name).Hash -ne $row.sha256) { throw $name }
    Write-Output "Verified $name"
}

