param([int]$StepId=-1)
$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$env:TEMP="$pwd\scratch";$env:TMP=$env:TEMP;$env:PYTHONDONTWRITEBYTECODE='1'
$env:OPENBLAS_NUM_THREADS=1;$env:MKL_NUM_THREADS=1;$env:OMP_NUM_THREADS=1
$names='E_D05','W_114','WE_114_D05'
if ($StepId -ge 0) {
 if($StepId -gt 2 -or (Test-Path $names[$StepId]) -or (Test-Path ../PAUSE_EQ)){throw 'Existing extraction or pause'}
 & abaqus python read_operating.py $StepId
 if ($LASTEXITCODE -ne 0 -or !(Test-Path "$($names[$StepId])/summary.json")){throw "failed extraction step $StepId"}
 exit 0
}
$end=(Get-Date).AddHours(2)
while (!(Select-String -Path native.out -SimpleMatch 'verified native operating solve' -Quiet)){
 if((Test-Path ../PAUSE_EQ) -or ((Get-Item native.err).Length -gt 0) -or (Get-Date) -gt $end){throw 'inspect native status'}
 Start-Sleep -Seconds 8
}
if ((Test-Path run.lck) -or !(Select-String -Path run.sta -SimpleMatch -Pattern 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' -Quiet)){throw 'lock or incomplete'}
$children=@()
foreach ($i in 2,0,1) {
 if (Test-Path "$($names[$i])/summary.json") {continue}
 do {
  if((Test-Path ../PAUSE_EQ) -or (Get-Date) -gt $end -or (Get-PSDrive D).Free -lt 6GB){throw 'pause or capacity'}
  $free=(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory
  $busy=@($children|Where-Object {!$_.HasExited}).Count
  if ($busy -eq 0 -or ($free -gt 1550000 -and $busy -lt 3)) {break}
  Start-Sleep -Seconds 8
 } while ($true)
 $p=Start-Process -FilePath (Get-Command pwsh.exe).Source -ArgumentList '-NoProfile','-File','auto_read.ps1','-StepId',$i -WorkingDirectory $pwd -RedirectStandardError "$pwd/read$i.err" -RedirectStandardOutput "$pwd/read$i.out" -WindowStyle Hidden -PassThru
 $children+=$p
 "$i $($p.Id) $(Get-Date -Format s)"
 Start-Sleep -Seconds 14
}
foreach($p in $children){$p.WaitForExit();if($p.ExitCode -ne 0){throw 'check reader logs'}}
'Read-only extraction complete'
