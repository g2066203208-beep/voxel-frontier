param([ValidateSet('R60','B60','RB60','R606','RB606','M4','M6','GR','GB','G0','GM','ZR','ZB','IR','IB')][string]$Case,[ValidateSet('check','run')][string]$Phase)
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$false
Set-Location -LiteralPath $PSScriptRoot
if((Get-Location).Drive.Name -ne 'D'){throw 'Use project disk D'}
$configfile=if($Case -in 'IR','IB'){'geometry_interior.json'}elseif($Case -in 'ZR','ZB'){'geometry_tangent.json'}elseif($Case -in 'GR','GB','G0','GM'){'geometry_grid.json'}elseif($Case -in 'M4','M6'){'geometry_matched.json'}else{'geometry.json'}
$config=Get-Content -Raw -Encoding UTF8 -LiteralPath $configfile|ConvertFrom-Json
if(!$config.$Case.sha256){throw 'Unknown case'}
Set-Location -LiteralPath $Case
if((Get-PSDrive D).Free -lt 2GB){throw 'Insufficient room for Abaqus scratch'}
if(Get-Process -Name standard,pre -ErrorAction SilentlyContinue){throw 'Solver already busy'}
$inp=(Get-FileHash -LiteralPath trial.inp -Algorithm SHA256).Hash
if($inp -ne $config.$Case.sha256){throw 'Input changed'}
if(Test-Path "$Phase.*"){throw 'Already submitted'}
if($Phase -eq 'run'){
 $ok=Get-Content 'approved.json' -Raw |ConvertFrom-Json
 if(($ok.hash -ne $inp) -or (!$ok.approved) -or ($ok.dat -ne (Get-FileHash -LiteralPath check.dat).Hash)){throw 'Audit required'}
}
$env:TEMP=(Resolve-Path -LiteralPath scratch).Path
$env:TMP=$env:TEMP
$env:TMPDIR=$env:TEMP
$env:ABA_TMPDIR=$env:TEMP
$cmd='D:\Abaqus\Commands\abaqus.bat'
$prm=@("job=$Phase",'input=trial.inp','cpus=4','memory=3600mb','mp_mode=mpi',"scratch=$env:TEMP",'interactive')
if($Phase -eq 'check'){$prm+='datacheck'}
$start=Get-Date
$meta=[ordered]@{case=$Case;phase=$Phase;sha256=$inp.ToLowerInvariant();start=$start.ToString('o');command="abaqus " + ($prm -join ' ');end='';seconds=0;exit_code=-1}
$meta|ConvertTo-Json |Set-Content "$Phase.exec.json" -Encoding UTF8
& $cmd @prm *> "$Phase.log"
$rc=$LASTEXITCODE
$stop=Get-Date
$meta.end=$stop.ToString('o')
$meta.seconds=($stop-$start).TotalSeconds
$meta.exit_code=$rc
$meta|ConvertTo-Json |Set-Content "$Phase.exec.json" -Encoding UTF8
Get-Content "$Phase.log" -Tail 6
exit $rc