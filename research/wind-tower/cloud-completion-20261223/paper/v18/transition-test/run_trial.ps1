param([ValidateSet('GRADE','LOW1','HIGH1','LOW05','HIGH05')][string[]]$Cases=@('GRADE','LOW1','HIGH1','LOW05','HIGH05'))
$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$ab="D:/Abaqus/Commands/abaqus.bat"
if (-not ($PSScriptRoot.StartsWith('D:\WT52\') -and (Test-Path $ab))) {throw 'Verify D: working location'}
function Assert-StaticTrial([string]$caseName,[string]$phase) {
    & python -B -X utf8 gate.py $caseName $phase
    if($LASTEXITCODE -ne 0){throw "Review $caseName $phase before any further processing"}
}
function Invoke-StaticStep([string]$caseName,[string]$logName,[string[]]$arguments) {
    if((Get-PSDrive D).Free -lt 3GB){throw 'Space reserve on D:'}
    if(Get-Process -Name standard,pre -ErrorAction SilentlyContinue){throw 'Other analysis still running'}
    $folder=Join-Path $PSScriptRoot $caseName
    Push-Location -LiteralPath $folder
    try {
        if(Test-Path -LiteralPath $logName){throw "Avoid duplicate invocation $caseName/$logName"}
        $record=(Get-Date -Format o)+"`t"+$ab+" "+($arguments -join " ")
        $record | Out-File -FilePath trial.history -Append -Encoding utf8
        Write-Output "$caseName $record"
        & $ab @arguments *> $logName
        $code=$LASTEXITCODE
        ((Get-Date -Format o)+" return "+$code) | Out-File -FilePath trial.history -Append -Encoding utf8
        if($code -ne 0){throw "Abaqus $caseName $logName stopped with $code"}
    } finally {Pop-Location}
}
foreach($item in $Cases){
    $env:TEMP=(Resolve-Path (Join-Path $item 'scratch')).Path
    $env:TMP=$env:TEMP
    Assert-StaticTrial $item 'input'
    $baseParams=@('input=run.inp','cpus=4','memory=3600mb','mp_mode=mpi',"scratch=$env:TEMP",'interactive')
    if(-not (Test-Path "$item/run_dc.dat")){
        Invoke-StaticStep $item "dc.log" (@('job=run_dc','datacheck')+$baseParams)
    }
    Assert-StaticTrial $item 'dc'
    if(-not (Test-Path "$item/run.dat")){
        if(Test-Path "$item/run.odb"){throw "Existing ODB $item"}
        Invoke-StaticStep $item "solve.log" (@('job=run')+$baseParams)
    }
    Assert-StaticTrial $item 'solved'
    if(-not (Test-Path "$item/verified")){
        Invoke-StaticStep $item 'extract.log' @('python','D:/WT52/W98/read_static.py','run.odb','verified')
    }
    Assert-StaticTrial $item 'verified'
}
