param([Parameter(Mandatory)][ValidateSet('RA9','IA9','RB9','IB9')][string]$Case,
 [Parameter(Mandatory)][ValidateSet('run_dc','run')][string]$Job,
 [Parameter(Mandatory)][string]$Abaqus)
$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
if($PWD.Drive.Name -ne 'D' -or -not(Test-Path -LiteralPath $Abaqus)){throw 'Path'}
$need=if($Job -eq 'run_dc'){2GB}else{3300MB}
if((Get-PSDrive -Name D).Free -lt $need -or (Get-Process -Name standard,pre,explicit -ErrorAction SilentlyContinue)){throw 'Resources'}
if((Test-Path -LiteralPath ..\..\I8R\NEW21_pilot_20261226\PAUSE_EQ) -or (Test-Path -LiteralPath PAUSE)){throw 'Paused'}
$cfg=Get-Content -LiteralPath ($Case+'_input.json') -Raw | ConvertFrom-Json
$deck=$cfg.new_sha256
if($Job -eq 'run'){
 $checked=Get-Content -LiteralPath ($Case+'_run_dc.json') -Raw | ConvertFrom-Json
 if(-not $checked.passed -or $checked.deck -ne $deck){throw 'Data Check'}
}
Set-Location -LiteralPath $Case
if((Get-FileHash -LiteralPath 'run.inp' -Algorithm SHA256).Hash -ne $deck){throw 'Input changed'}
if((Test-Path -LiteralPath "$Job.log") -or (Test-Path -LiteralPath "$Job.odb") -or (Test-Path -LiteralPath "$Job.dat") -or (Test-Path -LiteralPath "$Job.lck")){throw 'No overwrite'}
$env:TEMP=(Resolve-Path -LiteralPath 'scratch').Path
$env:TMP=$env:TEMP
$env:TMPDIR=$env:TEMP
$env:PYTHONPATH=$null
$env:PYTHONNOUSERSITE='1'
$env:PYTHONDONTWRITEBYTECODE='1'
$env:OMP_NUM_THREADS=$null
$env:OPENBLAS_NUM_THREADS=$null
$env:MKL_NUM_THREADS=$null
$opts=@("job=$Job",'input=run.inp','cpus=4','memory=3200mb',"scratch=$env:TEMP",'interactive')
if($Job -eq 'run_dc'){$opts+='datacheck'}
$t0=[DateTimeOffset]::Now
$ErrorActionPreference='Continue'
& $Abaqus @opts *> "$Job.log"
$rc=$LASTEXITCODE
$ErrorActionPreference='Stop'
$t1=[DateTimeOffset]::Now
$record=[ordered]@{case=$Case;job=$Job;start=$t0.ToString('o');end=$t1.ToString('o');seconds=($t1-$t0).TotalSeconds;rc=$rc;input=$deck;command=('abaqus '+(($opts -replace [regex]::Escape($env:TEMP),'./scratch') -join ' '))}
$record|ConvertTo-Json|Set-Content -LiteralPath "$Job.exec.json" -Encoding UTF8
Get-Content -LiteralPath "$Job.log" -Tail 6
exit $rc
