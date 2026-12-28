# 数据复核与再现

[分析包](shear_analysis.zip)中包含表格、脚本、缩减后的振型与指纹。[原始剖面小包索引](input_bundle.json)记录私有文件的名称、长度与 SHA-256，该文件单独保存，不在分析包内。跨设备获取前请以 Issue #52 已核验的归档位置为准。全部结果用历史数据后处理得到，未启动 OpenFAST、TurbSim 或 Abaqus。无需在论文中增加原生作业数。

## 1　无需大文件的复算

将分析包解压到独立 D 盘目录，在解压目录执行以下命令。环境为 Python 3.13.3、NumPy 2.2.5。作图另需 Matplotlib 及系统内的中文字体。脚本使用单线程数值库，只向新的输出目录写入。再次复核请另用新目录。

```powershell
$env:TEMP=$PWD.Path
$env:TMP=$PWD.Path
$env:MPLCONFIGDIR=Join-Path $PWD.Path 'mpl'
python -B -X utf8 projection.py check01 new_projection
python -B -X utf8 audit.py check01 new_projection new_audit
python -B -X utf8 figure.py new_audit new_figures
```

- `projection.py` 读入 4 份样本、5 个切变指数下的 150 路平均幅值。仅 144 路塔身通道的差参与位移与应力增量计算。6 路 RNA 在同一风场各剖面之间完全不变。脚本检查均布环力的虚功、振型反号不变性、先作差后投影与先投影后作差的一致性。
- `audit.py` 独立从方向和力臂归算 80 个总荷载向量均值，核对 128 个对照、8 个总合矩峰值的同刻分解，以及 952 行局部增量张量。归档复核结果见 [verification.json](verification.json)。
- `figure.py` 从 [paired_summary.csv](paired_summary.csv) 作图。归档图件以不超过 3 位小数显示风速。计算保留未舍入的 9.343881 与 19.20214 m/s。
- `check01/basis_static.npz` 含 90 阶频率、72 个环的平均位移振型、RNA 参考点平动振型、119 个监测点的六分量应力振型及位置编号。源回执和成组复核见 `check01/basis_static.json`。由 INP 坐标与 ODB 节点位置计算的高程差最大为 3.663×10⁻⁶ m，转成单精度时逐项相同。
- `sha256.csv` 列出压缩包内其他成员的内容摘要，供接收端复核。数字结果优先使用 CSV，不从图像读数。

## 2　跨电脑逐时复核基准荷载及改变剖面的对照

将私有 `WT52_shear4_inputs.zip` 放到分析包解压目录，保留压缩状态。该包只含四份可复核的源 BTS 中心剖面水平分量原始整数、解码参数、已映射 RNA 六路时程、几何及 A100 方向权重。每个风场同时保留原始 BTS 和 150 路数据的来源摘要。无法据此恢复整个转子平面或完整 BTS。

```powershell
python -B -X utf8 replay_input.py WT52_shear4_inputs.zip new_wind
```

程序首先核验小包及内部成员。解码原整数并重建基准塔身力后，将 12 000 行、150 列依次按小端双精度排列，以哈希逐字节核对四个 W98 基准输入，共 7 200 000 个值。随后重建五种剖面并比较主要 CSV 内容摘要。原测试记录见 `replay_checks.csv`。不同 NumPy、处理器或数学库可能引入末位差异，出现哈希不一致时应保留差异，不可将其当作原始版本通过。

## 3　从研究工作区重新读取原始资料

本机源文件清单见 `check01/sources.csv`，全部路径以 `D:/WT52` 为根。此操作需要完整 BTS、轮毂表、对应旧版端部力、W98 输入和模态归档。它是独立来源核对，日常复核可用前两节。

```powershell
python -B -X utf8 shear.py D:/WT52 full_wind
python -B -X utf8 basis_capture.py D:/WT52 full_wind
python -B -X utf8 projection.py full_wind full_projection
python -B -X utf8 audit.py full_wind full_projection full_audit
New-Item -ItemType Directory -Path regenerated
python -B -X utf8 capsule.py D:/WT52 full_wind regenerated/WT52_shear4_inputs.zip
```

生成小包时，`capsule.py` 会把新索引写到新小包的同级目录。示例为复算包单独创建目录，原始索引不受影响。各脚本均不调用结构求解程序。原版本的源文件应按摘要保存。

## 4　数据字典

|文件|单位与含义|
|---|---|
|check01/inputs_qc.csv|原始风场、旧映射和 W98 版本之间的绝对或归一差异。带 normalized 的字段为比值，未乘 100。historical_only 的两份文件仅作来源核对|
|check01/metrics.csv|240 行。T 为塔身直接受风，R 为 RNA，C 为两者逐时合成。数字 0 和 112 为力矩基点高程。F 指水平力向量 (FZ, FX)，单位 N。M 指水平外力矩向量 (MX, MZ)，单位 N·m。c1、c2 依次为前后分量。峰值覆盖 0～599.95 s，均值从 10 s 起算|
|check01/contrast.csv|128 行。quartile、outer、base_to_low、base_to_high 对应两个双端区间与相对原始剖面的两个单侧区间。peak_pct 为有符号变化率，peak_elasticity 为无量纲对数割线。bound_pct 为峰差上界占低端或原始参照峰的百分比|
|check01/accuracy.csv|192 行。5 点积分配地面零速，或 3 点积分配最低风速下延，两者均对照 3 点积分配地面零速。计算用未四舍五入数据|
|check01/controls.csv|主区间总合矩的参照峰时、新峰时和增量模最大时刻的有符号向量，时间相对于截取窗口起点|
|check01/mean_amplitude.csv|3 000 行。4 份风场 × 5 个指数 × 150 个平均幅值。需再按 mapping.csv 的方向系数转成实际施加力|
|projection01/height.csv|主区间的 72 环和 1 个机组点各 3 种截断阶数，位移单位 mm。tower_only_pct 仅以塔身平均荷载贡献的位移模为分母。固定端分母为零时留空|
|projection01/slices.csv|四种区间的代表环和参考点。分区点位由原始节点集决定。两侧环位移之差不可解释为接触张开|
|projection01/delta_tensor.csv|主区间的 119 个监测点、4 个风场和 30、90 阶两种截断下的应力张量增量，单位 MPa|
|projection01/tensor_test.csv|各区监测点上的范数及相对差异。相对应力差取自张量分量逐点比较。C31 不作强度判定|
|projection01/basis_test.csv|各阶数的虚功、统一参考下的分量误差与截断频率。对照值为 90 阶结果，不能作为真实误差上界|
|audit01/separation.csv|两端峰时相同的 8 组总合矩的投影项及二次项，两列之和等于相对变化率。比例列使用同一时刻各向量的模|
