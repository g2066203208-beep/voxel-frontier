$ErrorActionPreference='Stop'
Set-Location D:\WT52\I7R6
$last=0
while($true){
 $n=@(Get-ChildItem -Path 'EQ*\post.status').Count
 if($n -gt $last){
  & ../Pair20261220/runtime/python.exe -B summary.py >> summary.log 2>&1
  if($LASTEXITCODE -eq 0){$last=$n}
 }
 if($last -eq 12){break}
 if((Get-Content queue.log -Tail 1) -match 'failed|disk guard' -and $last -eq @(Select-String -Path queue.log -Pattern ' solved$').Count){break}
 Start-Sleep -Seconds 45
}

