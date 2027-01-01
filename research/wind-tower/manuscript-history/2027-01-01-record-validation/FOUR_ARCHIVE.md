# 四种构造的峰值时刻与法兰应力差图

[原生直接输入](NATIVE_PAIR.md) · [三类荷载](BOTH_WALLS.md) · [加厚效果和控制点改变](MIXED_EFFECT.md) · [逐项误差范围](PEAK_BOUND.md)

## 同一时刻能代表几处应力

在每个组合时段内，先对钢塔底节、法兰内区、法兰外区和混凝土顶节分别搜索峰值。就选取云图而言，把每处应力都不低于各自峰值 99% 的时刻列成集合。对比不同构造的云图时还须核对这些时刻能否重合。按 0.005 s 保存的模态时间点比较，不在采样点之间插值。第三列已包含第二列。

|比较构造|可共用同一时刻|各构造单独都能找到一帧|单独能找到但时刻不重合|至少一种构造需两帧|
|---|---:|---:|---:|---:|
|原塔和钢塔底节加厚|337|339|2|39|
|原塔和混凝土顶节加厚|352|352|0|26|
|原塔和两侧同时加厚|338|339|1|39|
|四种构造一起比较|336|339|3|39|

四种构造共用同一帧时，每个时段需满足 16 个读数条件。336 个时段能做到。另 42 个要分开看。对比图可用于解释同一时刻的传力。各区峰值的增减仍按各构造的全时程最大值比较。四构造共同取帧的 336 个时段中，用所选帧评价只加厚钢塔底节的效果，可以按 1% 误差界直接判定 332 个时段的钢侧峰值降低，却只能判定 26 个时段的法兰外区升高。剩下 310 个外区读数的峰值差区间包含零。

[时段计数](final_match_groups.csv) · [各区误判数](final_match_counts.csv) · [按误差界判定](final_bound_summary.csv) · [共同时间表与全部时刻数据](stored/common_time_4.zip)

## 同点同刻的应力差

25 m/s 极端湍流风，30 s 输入七度设防第 7 对地震动。下图均为两侧同时加厚减原塔，分别取原塔该区峰值时刻。点值采用未平均的积分点读数。各幅为 Abaqus/Viewer 根据两套原生模态场和时程恢复的差值图，图例各自取值，不同图的颜色不可直接相减。钢塔底节和混凝土顶节按相同单元编号及自然坐标对应，法兰几何不变。

|钢塔底节，77.630 s|混凝土顶节，77.645 s|
|---|---|
|![钢壁](solver_images/alterations/W25D07_T90_minus_original_S.png)|![混凝土壁](solver_images/alterations/W25D07_T90_minus_original_Ct.png)|
|法兰内区，77.635 s|法兰外区，77.665 s|
|![内区](solver_images/alterations/W25D07_T90_minus_original_Fi.png)|![外区](solver_images/alterations/W25D07_T90_minus_original_Fo.png)|

法兰外区原峰值点在 77.665 s 增加 1.542 MPa。加厚后的峰值出现在 77.660 s，两构造各取峰值时相差 1.543 MPa。同点同刻变化与各自的峰值之差应当分列。积分点回读记录见[各区比较](solver_images/alterations/maps_T90.csv)。

## 文件和复核方法

按需将所需 ZIP 内的相对路径展开到空工作目录。每个包用各自的 hashes.json 核对后保管清单，勿以 ZIP 内的同名清单覆盖其他包的记录。不同包中有相同数据，复查原文件散列一致时只取一次。

|用途|数据及校验|
|---|---|
|四构造时刻、误差界|[同一时刻](stored/common_time_4.zip) · [校验](stored/common_time_4.json) · [范围计算](peak_bound.py)|
|两侧加厚的逐案数值|[位置、时刻、沿高响应](stored/T90_readings.zip) · [校验](stored/T90_readings.json)|
|弯曲和时间对照|[振型与转角](stored/transfer_T90.zip) · [校验](stored/transfer_T90.json) · [时刻](stored/timing_T90.zip) · [校验](stored/timing_T90.json)|
|各构造的配对数据|[配对表](stored/S90B90T90_all_pair.zip) · [校验](stored/S90B90T90_all_pair.json)|
|法兰、塔壁差值图及读数|[四张图和积分点](stored/maps_T90.zip) · [校验](stored/maps_T90.json)|

共同时间计算只需 common_time_4.zip 和 peak_bound.py。在副本中执行以下两条命令，将输出同已提交的 final_match_groups.csv、final_match_counts.csv、final_bound_summary.csv 逐值核对。

```text
python matched_times.py replay_match A90 S90 B90 T90
python peak_bound.py replay_match replay
```

[两侧加厚求解回执](T90_run.json) · [模态与直接输入复核](T90_quality.json) · [原生只读提取回执](T90_extract/receipt.json) · [本地输入与提取物清单](stored/WT52_T90_native.json)。完整 ODB 与模型保留在原计算主机，仓库中上述压缩包保存的是复核数据与图。