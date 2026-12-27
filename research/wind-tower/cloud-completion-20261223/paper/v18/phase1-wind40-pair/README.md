# 第一阶段　40 m/s原塔配对补算与采样复核

2026 年 12 月 27 日。[事前登记](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8122091676) · [前序荷载审查](../phase1-load-review/README.md) · [验收单](result.json) · [工况覆盖](coverage.csv) · [方法和回执](methods_receipts.zip)

**本次只新增一个原生作业。** 固定 A100 原塔、1EWM1、第二风场及 +20° 偏航输入，补齐此前只有 Data Check 的一格。负偏航及第一风场两项沿用已有结果。前序报告中的“待补正偏航”和“W98 长风15项”均以本页为准。改动连接假设的 56、70 m/s 静力试算另列第二阶段，不增加第一阶段样本数。

![同风场偏航响应和采样影响](yaw40.png)

[矢量图](yaw40.pdf) · [两风场逐项配对](paired_effects.csv) · [第二风场取值和时刻](matched_quarter.csv)

## 同一风场内改变偏航方向

变化率为 100 ×（正偏航峰值 / 负偏航峰值 − 1）。风场只在本风速内配对，两个风场不能推断总体概率。机组取 160 m 参考点、0.005 s 历史。下表其他行取 0.25 s 场采样及末帧，第二风场正偏航为通过分量复核的模态恢复值，另外三条为原生帧。钢及法兰取总应力张量的 Mises 应力，C31 取最大主应力。弯矩增量模为同一截面的两个水平分量同步合成后取峰。

| 指标 | 风场1变化 | 风场2负偏航 | 风场2正偏航 | 风场2变化 |
|---|---:|---:|---:|---:|
|机组水平位移 / m|+68.84%|1.4971|2.1062|+40.69%|
|机组水平绝对加速度 / (m/s²)|+8.92%|0.8364|0.6608|−20.99%|
|158 m环水平加速度 / (m/s²)|+7.63%|0.7580|0.6616|−12.72%|
|钢塔底节 S01 / MPa|+87.85%|80.20|154.67|+92.85%|
|法兰内区 / MPa|+7.58%|335.98|360.01|+7.15%|
|法兰外区 / MPa|+55.45%|110.69|172.77|+56.09%|
|混凝土顶节 C31 / MPa|+62.70%|17.90|29.56|+65.11%|
|过渡截面弯矩增量模 / (MN·m)|+103.50%|46.84|98.06|+109.33%|

第二风场正偏航的四项应力峰和过渡截面弯矩增量模峰出现在 259.75 s，机组加速度峰为 398.250 s。原生场取样间隔 0.50 s，四项应力原生最高帧在 260.00 s，数值分别为 153.22、359.67、172.08、29.44 MPa，已另存原生关键帧张量、位移、坐标和束力。259.75 s 不能标为已有全场 ODB 帧。比较支持同时筛查局部应力和整体惯性，不能据此确定接触开缝、开裂、塑性发展或最优结构。

两组原生场均取 0.50 s 时，第一风场 158 m 环加速度变化率由 +7.63% 变为 −3.86%，因为第一风场正偏航漏掉 471.75 s 的原峰。第二风场取 0.50 s 时变化率为 −18.85%。旧负偏航未保存每帧法兰外区全域最大值，0.50 s 的相对变化只能给出界限，风场1为 +52.75%～+55.45%，风场2为 +55.47%～+59.20%。这些区间来自可见测点下界与已知全时窗极大值上界，不代表置信区间。0.25 s 原负偏航全域峰已有直接记录。

## 原生作业和独立核查

- Abaqus/Standard 2025。预应力、重力、30 阶模态、599.95 s 风荷载，积分步 0.005 s，119 990 个增量。Data Check 报告 3 s，原生求解器报告 1 079 s，不含启动和结束整理。已核对 DAT、MSG、STA 和控制台。与原输入相比，仅增加模态场及广义坐标历史、调整场输出频率，反向还原后与原始 INP 的 SHA-256 一致。命令、SHA-256、输入差异及两次回执见脚本包。输入阶段 job.json 和 input_difference.json 中的状态保留原意，验收状态以 result.json 为准。
- Data Check 和求解各有相同的 12 条 DAT 警告。转动惯量方向写库提示 1 条，二维厚度通用提示 1 条，钢混两侧 Tie 面网格提示 2 条，钢节约束微量调整提示 3 条，应变 LE 转换 2 条，模态初速度提示 1 条，梁曲率与扭转提示 2 条。无新增分析警告和错误。质量惯性、叶片及 Tie 解释沿用原模型限制，未单凭作业完成认定局部网格无误。应变按实际 E 分量读取。接触开闭不能从绑定模型推断。
- 原生输出含 1 201 个场帧、72 环、143 个参考截面、31 节混凝土、4 节钢塔、法兰及36根筋，机组有119 991个时刻。对每个分组，以全部重叠帧中有符号分量的最大绝对误差除以该组原生绝对峰值。共检查 638 552 484 个分量值，215 个非零响应组均小于项目事前 0.1% 线。固定端位移与加速度两组都恒为零。[支座反力两组](compare_signed.csv)分别为 0.29376%、0.12843%，未通过。仅按共同原生场比较基底弯矩，第二风场变化 +4.06%。不得发布由该恢复方法所得的 0.25 s 基底弯矩。
- [独立历史核查](monitor_qa.csv)另将未与原生场重叠的 1 200 个中间时刻、48 个法兰积分点、6 个有符号应力分量与原生 0.05 s 历史比较。345 600 个分量的最大绝对差为 4.09 Pa。这是同一模型内的数值核对，不代替试验验证。[17项指标核查](peak_checks.csv)含机组2项原始历史和15项恢复序列。0.50 s 配对共18项。控制峰先叠加静力基态与增量张量再计算，不重复加初态。
- 恢复依据见 SIMULIA [模态动力分析](https://docs.software.vt.edu/abaqusv2025/English/SIMACAEANLRefMap/simaanl-c-modaldynamic.htm)、[广义输出变量](https://docs.software.vt.edu/abaqusv2025/English/SIMACAEOUTRefMap/simaout-c-std-modalvariables.htm)和 [MODAL OUTPUT](https://docs.software.vt.edu/abaqusv2025/English/SIMACAEKEYRefMap/simakey-r-modaloutput.htm)。当前结果用于给定输入下的线性需求筛选。

## 归档与尚缺内容

W98 原塔长时动力风为 16/48，包括 50 m/s 六对及 40 m/s 两对。其余32项为原队列候选，不能一律写成论文必算项。四项稳态、历史运行风、旧七度罕遇、旧八度 EQ05、IR120 和局部试算分别计数。原停驻组合的 15 风样与同帧检验的 25 条时程保持原始分母，不将补算自动计入旧矩阵。风切变仍只作为剖面条件。地震固定轴的研究筛选只通过 4/9 组，场址长周期谱及组合适用性待核。

[8个私有数据包及完整SHA-256](drive_receipt.json)共 186 943 181 字节。原始 ODB 保留于本地。将下列 ZIP、[索引](archive_index.json)和[校验脚本](restore_fields.py)置于同一文件夹，执行 `python -B restore_fields.py` 即可合并双卷模态包并校验7组、92份文件。脚本只核验压缩包与归档字节，不调用求解器。原生输入包含原始日志，verified 包含逐帧量，cuts 为截面内力，coordinates 与 modes 包含恢复所需数组，pair 为对照，joint 含控制帧场和几何。

- [WT52_U40_S02_YP20_A100_20261227_input.zip](https://drive.google.com/file/d/1seqQIKnlvNp3hVBXXRmVlkCivptXXP41/view)
- [WT52_U40_S02_YP20_A100_20261227_verified.zip](https://drive.google.com/file/d/1nqQh8HJejDMWnQvki7rw8FaGDrs4DTcA/view)
- [WT52_U40_S02_YP20_A100_20261227_cuts.zip](https://drive.google.com/file/d/1tZ0wfWkEcbzPXKyrYDKcRK7Sh6mToGnM/view)
- [WT52_U40_S02_YP20_A100_20261227_coordinates.zip](https://drive.google.com/file/d/1_pYn0qTgPIf6bllHb-fBplGCdFt1TR7d/view)
- [WT52_U40_S02_YP20_A100_20261227_modes_part01of02.zip](https://drive.google.com/file/d/144JQKJDZCLkqjg-tHCCuPZwlvNMYfuvR/view)
- [WT52_U40_S02_YP20_A100_20261227_modes_part02of02.zip](https://drive.google.com/file/d/1Z7BWQku-oVW7_3lwoQ-awuwBlVxZ2rmR/view)
- [WT52_U40_S02_YP20_A100_20261227_pair.zip](https://drive.google.com/file/d/1HEExItlNPxfnYTtt5Z5waIDkTtOSr3aj/view)
- [WT52_U40_S02_YP20_A100_20261227_joint.zip](https://drive.google.com/file/d/1_dmJxJxR9dQVRJtEKp5zkIChZlqRkyOP/view)

[重复提交保护](queue_exclusion.json)仅识别本次 A100 单个工况，原输入和旧结果未改。原队列保持暂停。旧作业空间整理共移除确认无需重启的51个中间文件和有完整同内容 ZIP 的81个分卷。另有63个文件仅做无损压缩，内容哈希不变。详见[存储记录](storage.csv)。本阶段未删除任何生产 ODB。
