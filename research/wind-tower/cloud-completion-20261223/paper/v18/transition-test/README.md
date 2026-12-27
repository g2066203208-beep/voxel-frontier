# 从外区厚向弯曲到过渡板厚取值

[模型变更前登记](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8119091952) · [网格配对前登记](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8119398803) · [受力与尺寸推导](../response-mechanics/README.md)

## 实际计算

Abaqus 2025/Standard 串行执行。5 份几何输入各 4 步，另 2 份配对网格各 4 步，共 7 次 Data Check、7 次正式求解、28 个静力扰动步。均从预压和重力平衡开始，不累加前一个风步。沿用的是 4 个稳态风载荷，未增加独立风场。A100、IR120 采用既有原生结果，未重算。Data Check 通过与结构性能是否改善分开判断。

- [7 份原生回执汇总](native_jobs.csv)和[28 步平衡校核与整体响应](native_loadsteps.csv)保留 SHA-256、时间、警告与结果。所有分析阶段警告、错误均为 0。每案仍有 17 条既有输入警告和 192 条提示。仅规范化输入名及新增节点与单元造成的确定行号差后，逐条对比。两处界面从面密度提示限制作局部应力的绝对判定，三处钢段 Tie 的小调整、曲率提示及 B31、LE、输出重置等同母本。混凝土弹性单元不能解释为给出了损伤。
- [几何、求解及校验脚本，67 项文件](transition7_review.zip)含验证用数据、固定线位置、峰值和两种扰动的同位置差分。压缩包内有 SHA256.json。独立结果表在 geometry_evidence/mesh_pair/independent/PAIRED_RESULTS.md。首案 Data Check 使用 run_dc，正式使用 run，两者输入均为 run.inp，采用 cpus=4、memory=3600mb、mp_mode=mpi、D 盘 scratch、interactive。实际静力提取使用 W98/read_static.py。首案先人工核对输入警告再求解，其后脚本逐案检查完成状态和日志。
- 质量用实际单元体积和密度计算。过渡调整较 IR120 减少 66.48 kg。不同于强度等级，GRADE 为计算目录中几何候选代号。材料和筋端未改。

## 为什么取这些值

100 mm 依据原模型，120 mm 是继承的几何对照。增加 20 mm 可检验内侧抗弯刚度增加是否降低孔缘弯曲，但无证据表明 20 mm 是规范规定、施工建议或优化算法的解。此前对照中屈服输入、筋端同时变化。另取 109.624～109.716 mm 是按原过渡带的三排实际半径、两端板厚及板弯曲刚度的对数斜率推得。±0.5% 和 ±1% 只检验求导步幅，保持在局部，不能当作制造误差。厚向三层变六层，为查约 2% 的配对差是否随离散改变。

在 70 m/s 弯矩控制的稳态风姿态下，将过渡排厚度作为自变量。局部无量纲中心差分按 ±0.5% 与 ±1% 算得，外区弯曲项峰值分别为 0.403722 和 0.403718。钢底节等效应力峰值分别为 −0.011024 和 −0.011021。混凝土顶节第一主应力峰值分别为 −0.020074 和 −0.020070。含义是在该点附近增厚约 1% 会使外区弯曲项约增 0.40%，钢侧和混凝土侧相应指标略降。对半径 2.22 m 排的局部变量有效，不可外推到全板或大幅改型。

## 结果怎样解释

|相对 IR120 的逐案变化|三层|六层|
|---|---:|---:|
|外区总应力厚向一次项峰值|−2.281% 至 −1.846%|−2.229% 至 −1.864%|
|同一项体积加权 99 分位|−3.113% 至 −2.875%|−2.635% 至 −2.406%|
|仅风增量的厚向一次项峰值|+0.878% 至 +0.960%|+1.105% 至 +1.209%|
|钢塔底节等效应力峰值|+0.052% 至 +0.119%|+0.043% 至 +0.102%|
|混凝土顶节主拉应力峰值|+0.090% 至 +0.173%|+0.086% 至 +0.160%|
|混凝土顶节主压应力幅峰值|+0.237% 至 +0.268%|+0.227% 至 +0.256%|

外区总应力的厚向一次项与单独风增量各自寻峰，位置可以不同。70 m/s 力控制工况，三层模型的总应力一次项在 L98 处由 122.189 降至 119.932 MPa，同一线的风增量由 86.611 降至 86.331 MPa，而单独风增量最大值在 L9181 处由 94.163 升至 95.057 MPa。禁止用一个响应代替另一个。三层候选相对原 A100 的外区一次项仍高 6.30%～13.50%。相对 IR120 的局部代价得到部分缓解，整塔和所有邻区没有同时受益。

两网格配对变化最大相差 0.185 个百分点。IR120 自身外区积分点峰值随厚向细分却升高 8.97%～11.30%。现有证据支持外区总应力一次项变化方向，达不到宣称单点应力收敛、最优设计或动力破坏验算的条件。

## 归档

[全部清单](transition7_inventory.json)。私有文件保存 INP、DAT、MSG、STA、求解日志、检查回执、可重放应力张量和响应表。生产 ODB 在 D 盘保留，未放入下载包。

- [transition7_curve_native.zip](https://drive.google.com/file/d/1Ko9hlo4Pf205m5ByZL3GsnFoEQiw3pQe/view)　42948702 字节，SHA-256 `f4305e626839ae9cd27a231f4a406d3ad76e19432f0ad4d3781ced202f9fa2ff`
- [transition7_one_native.zip](https://drive.google.com/file/d/1X8oFBNTdwQpBd26o7a6w2syw5ZAP9j8S/view)　28731019 字节，SHA-256 `4ff9863c2ffde52c502c2e9562ef78f366b36d5444fc06637e3ab6c772302b02`
- [transition7_half_native.zip](https://drive.google.com/file/d/1fjyvMIGhIfKz30wecCnuOZ09xF9WB8KH/view)　28731260 字节，SHA-256 `1b83eea0bfc3122b7d4cc27f3f9e03db94f161096e3e8954440c5f4006804561`
- [transition7_IR6_native.zip](https://drive.google.com/file/d/1y5HXXhkQPyW34JdhE4I8Q0zvwnF-ThGw/view)　25088884 字节，SHA-256 `bb934e2c62d2847ee0cccb9247602f142f8a93929f51c6bcba1439c69855f23b`
- [transition7_GRADE6_native.zip](https://drive.google.com/file/d/1MDejLWA5kaCCiDHNpKfIVaIHmMu0yUqk/view)　25085478 字节，SHA-256 `affa4ce7b03e2de39b3fee8d0a18dd0266f7bdec9e8b40f000f36f88cb178314`