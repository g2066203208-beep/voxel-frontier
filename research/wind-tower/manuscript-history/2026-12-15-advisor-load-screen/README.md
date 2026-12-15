# 导师M05：高强度地震动备用记录受限谱拟合

原始证据：
- `public/thesis-studio/seismic-archive/second-suite/ordinary-rescreen/rescreen.json`，blob 83edd1ebbe7533723451823e747bf942a0f5b73a
- `public/thesis-studio/seismic-archive/v7/suite_spectrum.csv`，blob 75460c052108d160410ad40872bb29ac663cdc44
- `public/thesis-studio/seismic-archive/second-suite/ordinary-rescreen/spec_EMSC-20161030_0000029_SBT.csv`，blob 3f62ebc72d3174d7e38fd30dec873368e1d7a7b4
- `public/thesis-studio/seismic-archive/second-suite/ordinary-rescreen/spec_EMSC-20160824_0000006_CADA.csv`，blob 3ff46848f36a4d82ae171480241c0aeb313a4ebb
- `public/thesis-studio/seismic-archive/second-suite/ordinary-rescreen/spec_EMSC-20161026_0000095_CSA.csv`，blob 1143a35d0389e3975f989e6079c945f251032eb8
- `public/thesis-studio/seismic-archive/second-suite/ordinary-rescreen/spec_EMSC-20161030_0000029_VLN.csv`，blob dc09a3d355d2ba30bc0eb03882f7dbdc75e27626

继承26条核查记录严格筛查状态：4条、3事件，SBT与VLN同事件；不改变原筛查标识或原七波。对现有独立备用记录做真实数值计算，不假定已经下载新波。目标为原参数化谱乘2/3/4/6，31个周期点1.47874～10 s；谱线性插值，每事件一条记录，等权均值，最小化相对误差平方和，倍率0.5–3，坐标下降至变动<1e-12（最多10000扫）。20%最大偏差和倍率上限均为研究筛查假设，非规范值。原始事件数不足，故无论拟合误差都不得称为正式七波组。未做结构求解。

|目标倍率|优选组合|倍率|RMS/%|最大偏差/%|一阶周期偏差/%|
|---:|---|---|---:|---:|---:|
|2|SBT/CADA/CSA |1.3327/0.5000/1.1170 |23.68|46.63|-15.26|
|3|SBT/CADA/CSA |2.1416/0.5000/1.7530 |22.39|44.97|-13.79|
|4|SBT/CADA/CSA |2.9505/0.5000/2.3890 |21.77|44.14|-13.06|
|6|SBT/CADA/CSA |3.0000/2.4441/3.0000 |27.06|46.31|-25.16|

全部8次拟合均不满足筛查，结果完整保存。现有备用库不能直接承担导师要求的较高强度正式分析。需扩大实际记录来源，而非继续提高倍率或放宽频带、持续时间条件。现有主波组和敏感性分析仍有效于原定义范围。

复算：仓库根目录运行 `node research/wind-tower/manuscript-history/2026-12-15-advisor-load-screen/recompute.mjs`。本轮在会话中实际执行相同计算函数，未启动求解器。正文增补表3-23，不增加无关章节。
