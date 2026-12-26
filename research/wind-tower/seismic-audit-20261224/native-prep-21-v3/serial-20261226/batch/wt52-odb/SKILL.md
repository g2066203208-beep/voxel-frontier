---
name: wt52-odb
description: 在 D 盘 WT52 的 NEW21 八度罕遇 A100 七条记录中检查 Abaqus 状态、归档已完成的筛查数据并按授权清理 ODB。其他模型不适用。
---

以 D:/WT52/I8R/NEW21_pilot_20261226 为工作目录，运行 ./batch/wt52-odb/scripts/status.ps1。只读状态请求到此为止。暂停时停止操作，故障时保留现场，正在运行的串行程序不重启。无 ready 项就结束检查。

仅在有归档、清理授权时，按下列方式加载本地工具。使用 functions.exec，使用前核对固定哈希。只将 status 输出中 ready 的单个目录名传给 qarchive，逐项处理。如有正在读取或写入的作业先跳过该项。不得重跑已成功作业。

```js
let b='D:/WT52/I8R/NEW21_pilot_20261226'
let r=await tools.exec_command({workdir:b,login:false,cmd:"$f='batch/drive_archive_v1.json';if((Get-FileHash $f).Hash -ne '1E7BEA713E0F62069774E0C2B03B76ECD0762B454DFC0E875DD3DEA69A3E162E'){throw 'hash'};Get-Content $f -Raw",max_output_tokens:14000,yield_time_ms:30000})
if(r.exit_code!==0)throw Error('helper unavailable')
for(let [k,v] of Object.entries(JSON.parse(r.output)))store(k,v)
```

在同一工具会话内运行 `await eval(load('qarchive'))(key)`。它调用本地关键场提取、Drive 私有分卷回读、GitHub 逐案回执、Issue #52 与释放脚本。缺凭据或核验失败则保留原件。仅瞬时网络故障可重试一次。核对 GitHub 的 released.json，上传中断时对该工况再次调用只补传已存在的释放回执。七案都释放后再核对队列退出。

筛查应力按基态张量加一次增量，RNA 位移相对、水平合成加速度绝对。提取的关键帧仅包含原有输出场。不得据此认定材料破坏。
