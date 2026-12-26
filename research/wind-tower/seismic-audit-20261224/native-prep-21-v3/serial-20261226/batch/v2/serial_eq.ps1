param([int]$AdoptPID=0,[switch]$InspectOnly)
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
if($root -ne 'D:\WT52\I8R\NEW21_pilot_20261226'){throw 'wrong root'}
Set-Location -LiteralPath $root
$env:TMP=$root;$env:TEMP=$root;$env:PYTHONDONTWRITEBYTECODE='1'
$env:OPENBLAS_NUM_THREADS='1';$env:MKL_NUM_THREADS='1';$env:OMP_NUM_THREADS='1'
$batchDir=$PSScriptRoot
$queue='R05','R03','R04','R07','R02','R06','R01'
$pkg="$root\package"
function Write-QuakeStatus([string]$Message){
    "$(Get-Date -Format o) PID=$PID $key $Message" | Add-Content -LiteralPath "$batchDir\queue.log"
}
function Assert-QuakePath([string]$Target) {
    if((Get-Item -LiteralPath $Target).LinkType){throw "redirect $Target"}
}
function Copy-QuakeFile([string]$Source,[string]$Target){
    if(!(Test-Path -LiteralPath $Target)){Copy-Item -LiteralPath $Source -Destination $Target}
    Assert-QuakePath $Target
    if((Get-FileHash -LiteralPath $Source).Hash -ne (Get-FileHash -LiteralPath $Target).Hash){throw "conflict $Target"}
}
function Confirm-QuakeOutput([string]$Base,[string]$Expected){
    if(Test-Path "$Base/run.lck"){throw 'locked ODB'}
    if(!(Test-Path "$Base/run.odb")){
        $done=Get-Content "$Base/released.json" -Raw|ConvertFrom-Json
        $pilot=Get-Content "$Base/pilot_results.json" -Raw|ConvertFrom-Json
        $fields=Get-Content "$Base/fields_remote.json" -Raw|ConvertFrom-Json
        $remote=Get-Content "$Base/remote_verified.json" -Raw|ConvertFrom-Json
        $git=Get-Content "$Base/github_verified.json" -Raw|ConvertFrom-Json
        $id=Split-Path $Base -Leaf
        $retired=@($done.removed|Where-Object name -eq 'run.odb')
        if($done.key -ne $id -or $done.odb_retained -ne $false -or $retired.Count -ne 1 -or $retired[0].sha256 -ne $pilot.odb_sha256 -or $pilot.inp_sha256 -ne $Expected -or $fields.critical.source_odb -ne $pilot.odb_sha256 -or $fields.critical.inp -ne $Expected -or $remote.case_id -ne $id -or $fields.case_id -ne $id -or $remote.archives.Count -ne 2 -or $git.key -ne $id -or $git.issue -notmatch '^https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-\d+$'){throw 'release evidence'}
        if((Get-FileHash "$Base/$($id)_fields.zip").Hash -ne $fields.critical.sha256){throw 'field checksum'}
    }
    if(!(Select-String "$Base/run.sta" -Pattern 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' -Quiet) -or !(Select-String "$Base/solve_console.log" -Pattern 'Abaqus JOB run COMPLETED' -Quiet)){throw 'native completion'}
    if(!(Select-String "$Base/run.msg" -Pattern '^\s*0\s+ERROR MESSAGES' -Quiet) -or !(Select-String "$Base/run.msg" -Pattern '^\s*0\s+WARNING MESSAGES DURING ANALYSIS' -Quiet)){throw 'native diagnostics'}
    $summary=Get-Content "$Base/verified/summary.json" -Raw |ConvertFrom-Json
    if($summary.status -ne 'EXTRACTED' -or $summary.source_deck_sha256 -ne $Expected -or $summary.model -ne 'A100' -or ($summary.case_id+'_A100') -ne (Split-Path $Base -Leaf)){throw 'summary identity'}
}
function Test-QuakePause {return (Test-Path "$root/PAUSE_EQ")}
$targets=Import-Csv "$pkg/screen_receipts.csv" | Where-Object {$_.case_id -match '^NEW21_I8R_R0[1-7]$' -and $_.model -eq 'A100'}
if($targets.Count -ne 7 -or @($targets.source_input_sha256|Sort-Object -Unique).Count -ne 7){throw 'queue identity'}
$files=@{'prepare_native.py'='E7011B34F821BC366AE882BF7043FA1865BBF7FFBD17BF79F3D72200373E79A1';'prepare_output_v2.py'='5B406FAFC6699E74521CCC9708EDEBB8FFF591DE381CEFD3C53FA2AE3F3CDEE1';'RUN_DC_ONLY.ps1'='9B869279A49850358A807D58EF8D98BAD497864AF5057CB4908225BEE80E2D4D';'screen_receipts.csv'='094A477DE4D613F2B147ADB90FCDC14BFA7F87CF54BB7158CFB42A2E331D4DDA';'input_manifest63.csv'='B0D1CEA4DD5034670203FC3A1A3AB21330DE7D654C822DD4E89D410CFE89376D'}
foreach($f in $files.Keys){if((Get-FileHash "$pkg/$f").Hash -ne $files[$f]){throw $f}}
foreach($r in $queue){
    $key='NEW21_I8R_'+$r+'_A100'
    $row=@($targets|Where-Object {$_.case_id+'_A100' -eq $key})
    if($row.Count -ne 1 -or (Get-FileHash "$pkg/priority/$key.inp").Hash -ne $row[0].deck_sha256){throw $key}
    if($InspectOnly){"$key $($row[0].duration_s)s $($row[0].expected_max_frames) frames"}
}
if($InspectOnly){return}
$lock=[IO.File]::Open("$batchDir/serial.lock",'OpenOrCreate','ReadWrite','None')
$key='queue'
try{
 Write-QuakeStatus 'start I8R only; serial; keep ODB'
 foreach($r in $queue){
    Set-Location -LiteralPath $root
    $env:TEMP=$root;$env:TMP=$root
    $cid='NEW21_I8R_'+$r;$key=$cid+'_A100'
    $dir="$root\$key";$row=$targets|Where-Object case_id -eq $cid
    if(Test-QuakePause){Write-QuakeStatus 'PAUSED';return}
    if(Test-Path $dir){Assert-QuakePath $dir}
    if(Test-Path "$dir/local_archives.json"){
        Confirm-QuakeOutput $dir $row.deck_sha256
        $receipt=Get-Content "$dir/pilot_results.json" -Raw|ConvertFrom-Json
        if($receipt.case -ne $key -or $receipt.inp_sha256 -ne $row.deck_sha256){throw 'existing result conflict'}
        $z=Get-Content "$dir/local_archives.json" -Raw|ConvertFrom-Json
        if($z.Count -ne 2){throw 'archive count'}
        foreach($a in $z){
            if($a.name -notin @("${key}_pilot.zip","${key}_joint.zip") -or (Get-FileHash "$dir/$($a.name)").Hash -ne $a.sha256){throw 'archive checksum'}
        }
        Write-QuakeStatus 'skip archived';continue
    }
    if($r -eq 'R05'){throw 'reference must never be resubmitted'}
    if($AdoptPID -and $r -eq 'R03'){
        $child=Get-CimInstance Win32_Process -Filter "ProcessId=$AdoptPID"
        if($child){
            if($child.Name -ne 'pwsh.exe' -or $child.CommandLine -notmatch '-File run_batch\.ps1$' -or !(Test-Path "$dir/solve_console.log")){throw 'unexpected worker'}
            Write-QuakeStatus "adopt running worker $AdoptPID"
            Wait-Process -Id $AdoptPID -ErrorAction SilentlyContinue
        }
        if(!(Test-Path "$dir/verified/summary.json")){throw 'review existing R03 worker; no resubmission'}
    }
    if(!(Test-Path "$dir/verified/summary.json")){
        foreach($file in 'run.sta','run.lck','run.msg','run.odb','solve_console.log','verified'){
            if(Test-Path "$dir/$file"){throw "previous job $file retained; review before proceeding"}
        }
        $need=5.75GB + [math]::Ceiling([double]$row.duration_s*25MB)
        while((Get-PSDrive D).Free -lt $need -or (Get-Process standard,pre,explicit -ErrorAction SilentlyContinue) -or (Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory -lt 3500KB){
            if(Test-QuakePause){Write-QuakeStatus 'PAUSED';return}
            Write-QuakeStatus "waiting for idle solver, 3500 MiB RAM and $need bytes on D"
            Start-Sleep 45
        }
        if(Test-QuakePause){Write-QuakeStatus 'PAUSED';return}
        if(!(Test-Path $dir)){
            Write-QuakeStatus 'prepare verified screen input'
            python -B "$pkg/prepare_output_v2.py" materialize --package $pkg --case $cid --model A100 --dest $dir --profile screen
            if($LASTEXITCODE){throw 'materialize'}
        }
        Assert-QuakePath $dir
        if((Get-FileHash "$dir/run.inp").Hash -ne $row.deck_sha256){throw 'INP mismatch'}
        Copy-QuakeFile "$pkg/RUN_DC_ONLY.ps1" "$dir/RUN_DC_ONLY.ps1"
        foreach($f in 'verify_start.py','wind_read.py','run_batch.ps1','verify_case.py'){Copy-QuakeFile "$batchDir/$f" "$dir/$f"}
        Set-Location -LiteralPath $dir
        New-Item -ItemType Directory -Force scratch|Out-Null
        Assert-QuakePath "$dir/scratch"
        $env:TEMP="$dir\scratch";$env:TMP=$env:TEMP
        if(!(Test-Path datacheck_receipt.json)){
            if((Test-Path run_dc.dat) -or (Test-Path datacheck_console.log)){throw 'prior DC, retain and review'}
            Write-QuakeStatus 'Data Check'
            "$(Get-Date -Format o) I8R A100 linear research screen, no code acceptance. ./RUN_DC_ONLY.ps1 -CPUs 4 -MemoryMB 3200 -ReviewedRelease" | Add-Content pilot.log
            & ./RUN_DC_ONLY.ps1 -CPUs 4 -MemoryMB 3200 -ReviewedRelease *> datacheck_launch.log
        }
        if(Test-QuakePause){Write-QuakeStatus 'PAUSED';return}
        Write-QuakeStatus 'review, solve and extract'
        & ./run_batch.ps1 *> launch.out
    }
    Set-Location -LiteralPath $dir
    $env:TEMP="$dir\scratch";$env:TMP=$env:TEMP
    Confirm-QuakeOutput $dir $row.deck_sha256
    Write-QuakeStatus 'native success and extraction complete; checking critical fields'
    foreach($f in 'joint_read.py','joint_check.py','audit_eq.py','transition.py','modal_checks.py','pack_eq.py'){Copy-QuakeFile "$batchDir/$f" "$dir/$f"}
    if(!(Test-Path joint_v1/joint.npz)){
        & abaqus python joint_read.py *> joint_read.log
        if($LASTEXITCODE -or !(Test-Path joint_v1/joint.npz)){throw 'read joint'}
    }
    if(!(Test-Path ($key+'_joint.zip'))){
        python -B joint_check.py $key *> joint_check.log
        if($LASTEXITCODE){throw 'joint check'}
    }
    foreach($task in 'audit_eq','modal_checks','transition','pack_eq'){
        Write-QuakeStatus $task
        python -B "$task.py" *> "$task.log"
        if($LASTEXITCODE){throw "inspect $task.log"}
    }
    if(!(Test-Path local_archives.json)){throw 'missing local receipt'}
    Write-QuakeStatus 'validated local archives; original ODB retained'
 }
 $key='queue'
 Write-QuakeStatus 'I8R 7/7 local complete; no next suite'
}catch{
 Write-QuakeStatus ("CHECK REQUIRED "+$_.Exception.Message+" "+$_.ScriptStackTrace)
 throw
}finally{$lock.Dispose()}

