param([ValidateSet('R4','I4','I2','R8')][string]$Mesh,[ValidateSet("dc","analysis")][string]$Action)
$ErrorActionPreference='Stop'
Push-Location -LiteralPath (Join-Path $PSScriptRoot $Mesh)
try{
if(!$PWD.Path.StartsWith('D:\WT52\I8R\NEW21_pilot_20261226\stage2_transfer_20261229\') -or (Get-PSDrive -Name D).Free -lt 4450MB){throw 'disk'}
if((Test-Path -LiteralPath '../../PAUSE_EQ') -or (Get-Process -Name standard,pre,explicit -ErrorAction SilentlyContinue)){throw 'pause or busy'}
$a=Get-Content case.json -Raw -Encoding UTF8|ConvertFrom-Json
if($a.key -ne $Mesh -or (Get-FileHash restart.inp).Hash -ne $a.sha256){throw 'input'}
foreach($p in $a.restart.PSObject.Properties){if ((Get-FileHash -LiteralPath ('parent.'+$p.Name)).Hash -ne $p.Value){throw $p.Name}}
$job='dc'
$flag=@('datacheck')
if($Action -eq 'analysis'){
    $z=Get-Content -LiteralPath dc_review.json -Raw -Encoding utf8|ConvertFrom-Json
    if(!$z.released -or $z.input -ne $a.sha256 -or $z.dat -ne (Get-FileHash -LiteralPath dc.dat).Hash){throw 'check'}
    $job='cont'
    $flag=@()
}
if(Test-Path "$job.*"){throw "existing $job"}
$env:TEMP=Join-Path $PWD.Path 'scratch'
$env:TMP=$env:TEMP
$null=New-Item -ItemType Directory -Path $env:TEMP -Force
$env:PYTHONDONTWRITEBYTECODE='1'
$start=Get-Date
$arguments=@("job=$job","oldjob=parent","input=restart.inp")+$flag+@('cpus=4','memory=3200mb',"scratch=$env:TEMP",'interactive')
& 'D:\Abaqus\Commands\abaqus.bat' @arguments *> "$job.log"
$ret=$LASTEXITCODE
[PSCustomObject]@{mesh=$Mesh;command='abaqus '+($arguments -join ' ');started=$start.ToString('o');elapsed_s=((Get-Date)-$start).TotalSeconds;ret=$ret;sha256=$a.sha256}|ConvertTo-Json|Set-Content -LiteralPath "$job.json" -Encoding UTF8
Get-Content "$job.log" -Tail 8
if($ret -ne 0 -or !(Select-String -LiteralPath "$job.log" -SimpleMatch "Abaqus JOB $job COMPLETED")){throw 'solver log'}
if(Select-String -LiteralPath "$job.dat","$job.msg" -Pattern '\*\*\*\s*ERROR'){throw 'dat/msg'}
if($job -eq 'cont' -and !(Select-String -LiteralPath cont.sta -SimpleMatch 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY')){throw 'incomplete'}
}finally{Pop-Location}