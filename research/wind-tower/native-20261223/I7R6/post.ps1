$ErrorActionPreference='Stop'
$root='D:\WT52\I7R6'
while($true){
 $log=Get-Content "$root\queue.log"
 $todo=@($log|Where-Object {$_ -match ' solved$'}|ForEach-Object {($_ -split ' ')[1]}|Where-Object {!(Test-Path "$root\$_\post.status")})
 foreach($name in $todo){
 if($name -notmatch '^EQ0[124567]_(A100|IR120)$'){throw 'Unexpected job'}
 Set-Location "$root\$name"
 if((Test-Path run.lck) -or !(Select-String -Path run.sta -Pattern 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' -Quiet)){continue}
 $env:TEMP="$root\$name\scratch";$env:TMP=$env:TEMP
 abaqus python plate.py > plate.txt 2>&1
 abaqus python extract.py run.odb . extracted > extract.txt 2>&1
 $ok=(Test-Path extracted/summary.json) -and (Test-Path plate_peaks_MPa_s_el_ip.json)
 if($ok){$s=Get-Content extracted/summary.json -Raw|ConvertFrom-Json;$m=Get-Content preflight.json -Raw|ConvertFrom-Json;$ok=$s.ring_output_complete -and $s.history_samples -eq $m.source.npts -and [math]::Abs($s.history_last_s-[double]$m.source.end_time_s) -lt .001}
 (Get-FileHash run.odb).Hash|Set-Content odb.sha256 -Encoding ascii
 "$ok"|Set-Content post.status
 "$(Get-Date -Format s) $name $ok"|Add-Content "$root\post.log"
 }
 if(@(Get-ChildItem -Path "$root\EQ*\post.status").Count -eq 12 -or ($log[-1] -match 'failed|disk guard' -and $todo.Count -eq 0)){break}
 Start-Sleep -Seconds 20
}

