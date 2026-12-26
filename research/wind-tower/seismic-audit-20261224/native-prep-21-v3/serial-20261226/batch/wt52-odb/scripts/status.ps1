$ErrorActionPreference='Stop'
$root='D:\WT52\I8R\NEW21_pilot_20261226'
Set-Location -LiteralPath $root
$ready=@();$released=@();$local=@();$other=@()
foreach($i in 5,3,4,7,2,6,1){
 $key="NEW21_I8R_R0$($i)_A100"
 if(Test-Path "$key/released.json"){$released+=$i}
 elseif((Test-Path "$key/local_archives.json") -and !(Test-Path "$key/run.lck") -and !(Test-Path "$key/run_dc.lck") -and (Test-Path "$key/run.odb") -and (Select-String -LiteralPath "$key/run.sta" -Pattern 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' -Quiet)){
  if((Test-Path "$key/field_receipt.json") -or !(Test-Path "$key/key_fields.log")){$ready+=$key}else{$local+=$i}
 }elseif(Test-Path $key){$other+=$i}
}
[ordered]@{pause=(Test-Path PAUSE_EQ);freeGiB=[math]::Round((Get-PSDrive D).Free/1GB,1);released=$released;ready=$ready;fields_check=$local;active_or_review=$other;last=(Get-Content batch/queue.log -Tail 1)}|ConvertTo-Json -Compress