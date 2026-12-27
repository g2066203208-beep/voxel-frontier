# 第四章原生计算与重建条件核对（2026-12-27）

## 对老师汇报的建议口径

目前用原构造 A100 的 15 条停驻动力风、4 个稳态风姿态、7 条新版八度罕遇原生单震时程筛选整体和结合部控制需求。另有 11.4 m/s 正常湍流风、七度设防候选 D05 及其组合的同一基态三步原生对照。因此这个主分析基准集按响应步为 **单风 20、单震 8、风震 1**。既有 FE21 两档运行风时程及一条分离风时程用于扩展重建，另行说明。90 阶复核、网格、预压与材料对照都没有增加独立的荷载样本。

在 **W98、旧七度及八度罕遇、NEW21 原方向、FE21、D05 对照系列** 这些有本地逐案证据的批次内，58 个正常结束作业共 86 个荷载响应步，分别为 **单风 38（含 8 个静力步）、单震 28、组合 20**。另一个中断作业保全了一个完整的 F11 组合步，纳入后是 59 个有有效输出的作业来源、87 个有效响应步，分列为 **38、28、21**。这两组计数的唯一差别就是 F11。没有纳入未完成的响应步。上述数据包括模型对照和模态复核，不代表独立样本量。更早的 R4 及其他模型单列于文末。

## 计数依据

| 批次及构造 | 正常结束作业 | 中断作业有完整步 | 单风 | 单震 | 组合 | 使用范围 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| W98 A100 | 16 | 0 | 19 | 0 | 0 | 15 动力和 4 静力 |
| W98 IR120 | 4 | 0 | 7 | 0 | 0 | 3 动力和 4 静力 |
| 旧七度罕遇 A100、IR120 | 14 | 0 | 0 | 14 | 0 | TCU068、EQ01、02、04、05、06、07 各两构造 |
| 旧八度罕遇 A100、IR120 | 2 | 0 | 0 | 2 | 0 | 同一 EQ05，两构造 |
| NEW21 八度罕遇 A100 | 7 | 0 | 0 | 7 | 0 | 新版 R01～R07 原方向 |
| FE21 A100 | 3 | 1 | 4 | 1 | 6 | 第六个组合为保全的 F11 |
| FE21 IR120 | 4 | 0 | 5 | 1 | 7 | H120 含原生 W11 和 D11 |
| A100 D05 基准 30 阶 | 1 | 0 | 1 | 1 | 1 | 风、震、组合三独立扰动步 |
| A100 D05 对照 90 阶 | 1 | 0 | 1 | 1 | 1 | 同一输入的模态及采样检验 |
| A100 同厚 Q420N 对照 | 1 | 0 | 1 | 1 | 1 | 名义材料对照，仍为线性动力扰动 |
| D05 网格 L6、C48、C96 和预压 P99、P101 | 5 | 0 | 0 | 0 | 5 | 仅组合，控制变量复核 |

本地逐项核对 [87 行响应步](native_steps.csv)、[分批次及构造汇总](by_model_batch.csv)、[98 份输入跟踪](wind98_check.csv)、[重建与重复项](reconstruction.csv)。路径以 D:/WT52 为根。运行 [audit_counts.py](audit_counts.py) 可根据清单和回执复核四表。脚本只读已有轻量结果、状态文件尾部和现存指纹，不打开原生数据库，不重算大文件的摘要。生产步须同时有 STA 和控制台完成标志以及对应的提取摘要或核验回执。唯一例外是逐帧验证过的 F11。输入指纹沿用原审计，FE21 A、B 两组取 legacy_hashes.csv 的 cont.inp。原改两构造的重启动文件可能相同，其父模型不同。

### W98 的检查、求解与偏航对照

| 风速（m/s） | 原队列 Data Check | 已有 A100 响应步 | 已有 IR120 响应步 | 判定 |
| --- | ---: | ---: | ---: | --- |
| 25 | 24 | 0 | 0 | NTM 与 ETM 各 6 风样，已有荷载、筛查和输入检查，未核到 W98 正式响应 |
| 40 | 24 | 3 | 0 | S01 ±20° 和 S02 −20°，仅一对完整偏航对照 |
| 50 | 24 | 12 | 3 | A100 六风场 ±8°。IR120 只有 S01 ±8° 和 S02 −8° |
| 56 | 与 70 共用 2 份 | 2 | 2 | 静力扰动，M、F 两姿态 |
| 70 | 同上 | 2 | 2 | 静力扰动，M、F 两姿态 |
| 9.343881、10、11.4、15、19.20214、24 | 共 24 | 0 | 0 | 仅指 W98 队列，不能据此否定 FE21 及 D05 的运行风结果 |

[98 份原始检查](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8031418881)对应 104 个工况。96 份动力输入各有 12 条警告，2 份静力输入各有 17 条，错误均为零，状态仍标为需复核。正式生产使用筛查输出版本或增加应变输出的 DMP 版本，不能把检查 INP 当作求解 INP。[静力首次 SMP 失败](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8028949776)不计。[A100 第 19 组](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8084318518)后原队列暂停，W98 共 26 个工况有正式证据。仅就原队列，尚有 78 个工况未见正式求解，不代表论文需要全部补算。

50 m/s 前两风场、两偏航、两构造的 8 格子集中有 7 格正式结果，[S02 正偏航 IR120 仍缺时程](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8117191710)。这 7 格已包含于该风速的 15 步。偏航、地震分量绕竖轴旋转、来流气象方位是不同变量。没有将风切变场址统计或角度扫描计为新增原生风样。[25、40、50 风荷载及 BF8 筛查回执](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-7999866101)也不等于完成 Abaqus。

### 易混淆的地震和 FE21 步名

- [旧七度 14 步](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-7993991400)是七条旧记录与两构造。[旧八度 EQ05](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8088890796)两份 E_I8R_EQ05 均完成 84.995 s，A100、IR120 机组位移峰值分别为 0.516312、0.516249 m。旧批 36 环输出与新版 72 环输出不同。原计划余下十份旧八度输入未见正式完成证据。旧 EQ05 与新版 R05 的标签、来源均不同，不替代新版记录。[新版 R01～R07](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8090126349)只有 A100 七条原生。新版七度罕遇七条为线性重建。D05 属七度设防。
- [FE21 的 A 组](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-7898280080)每构造 E07、W09、W19、C09、C19 五步。[B 组](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-7899142891)每构造 W15、W24、C15、C24 四步。两批次的 FE21 E07 与旧 I7R6 EQ07 同波，幅值比为 0.94034636195，见 stage2_identification_20261226/legacy_EQ07_scale.csv。两种定幅计为不同响应步，不能算作独立地震记录。
- [R 组 F11 保全记录](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-7901203586)与 FE21/R/savedF/model.json 一致。F11 是 11.4 m/s 与旧七度多遇 EQ07 的组合，C11 是同风与旧七度罕遇 EQ07 的组合。FE21/R/post/savedF_check.json 记载中断作业的 F11 有 280 帧至 278.995 s，下一步 C11 有 0 帧。只计前者。另一次 R/cont 仅算 C11，完成 280 帧，仅计一次。R120 对应 F11、C11 两步均完整。
- [H120 的 W11 与 D11](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-7902576390)分别是 IR120 单风、风与旧七度设防 EQ07 的组合。两步各有 280 帧。D11 减 W11 的地震分量没有另算原生单震。A100 长窗单风 W11 从 C11 减 E07 恢复，另有 D05 试验的短窗 W_114 原生步。二者不能算两种独立风输入。
- [12 月 25 日旧表](https://github.com/g2066203208-beep/voxel-frontier/blob/1fad78f9c3dc3dfdfe9d3e524ab5325cd4d48b27/research/wind-tower/cloud-completion-20261223/abaqus-results-consolidated-20261225/case_results.csv)的 58 行包含八度旧 EQ05 两条待补提和 W11 两条重建。后者无需在 H120 原生步之外再加一次。该表和本轮 58 个正常结束作业计量单位不同。

## 线性重建、方向与取样

- [九类地震](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8092196351)原方向为 63 个条件，21 对记录按三个烈度档缩放，含七条新版原生罕遇和一条 D05 原生的对应条件。90 阶按同组 63 格重建，不能将 30、90 阶两表当成 126 种输入。两套正交单位脉冲各 1 个作业、2 步，只生成响应基函数，不是额外的天然地震记录。
- 八度罕遇单震七条各 24 个方向共 168 格。R05 单震 360 个方向重合 24 格，方向表并集 504 格，已含 7 个原方向。方向改变的是既有地震时程，不增加事件数。
- [运行组合](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8117191710)为 3 风样×7 条七度设防候选记录共 21 格。已含 11.4 m/s 与 D05 原生对照。原 18 格及后补的 3 格不再另加。覆盖 160 m 机组参考点和法兰 48 共同积分点，不能扩展为 21 套整塔全场。
- [停驻组合](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8091616813)在 30 s 起震下有 2,520 个方向条件，40 和 50 m/s 分别 504、2,016。两个极性及 30、40、50 s 起震时刻的 630 格中重合 210，基础并集 2,940。仅 630 格具备同口径沿高与截面数据。R05 另按 1° 逐向核对 15 风样共 5,400 格，按风样、地震记录、方向、起震时刻去除重合 360 格，含加密时的并集为 7,980。正文宜报告基础 2,940，另说明加密范围，不能称为原生求解次数。

## 更早 R4 和其他历史结果的使用边界

[PR #64 及后续 13 项已完成、1 项中断清单](https://github.com/g2066203208-beep/voxel-frontier/blob/c0bcce90801b8b148a176dccf7df55bda6708f61/research/wind-tower/manuscript-history/2026-12-19-advisor-scope/audit/jobs.csv)和[证据索引](https://github.com/g2066203208-beep/voxel-frontier/blob/c0bcce90801b8b148a176dccf7df55bda6708f61/research/wind-tower/manuscript-history/2026-12-19-advisor-scope/EVIDENCE.md)可追溯。以下历史记录分组列示，不并入上述限定范围 87 步。历史凭据沿用已提交的回读记录，未重新解压大文件。

| 历史标识 | 已知方法和数量 | 限制 |
| --- | --- | --- |
| R4 原构造 W100、C100 及 IR120 W、C | 2 个风相关、2 个组合相关模态步。原构造 600 s 取前 110 s，IR120 为独立 110 s | [旧输入勘误](https://github.com/g2066203208-beep/voxel-frontier/blob/0d92f31740fd5d1b7e6c1ad018ed3178f67e7a67/research/wind-tower/manuscript-history/2026-12-20-multispeed/new21/rated/MANUSCRIPT_CORRECTIONS.md)确认四者动力步均附加重力。不能按纯风或纯风震解释。W、C 已含于 PR #64 |
| PR #64 的 H22、K03、K05 | 1 单风 HW22_NTM 110 s，2 单震 R4_EQ03_ONLY、R4_EQ05_ONLY，189.315 和 84.995 s | [研究谱与映射说明](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-7837886021)。旧谱不等同正式烈度，22 m/s 的映射与其他风档有别 |
| 更早 R4_EQ04_ONLY | 原构造及 IR120 各 1 个 79.995 s 单震步 | [原构造 ODB 回读](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-7798419837)和[内环对照](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-7805340418)。遵循[后续更正](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8095072839)，不计 140 mm |
| DYN_NTM_PILOT | 20 s 单风直接动力试算 1 项，有原生场回读 | [原生时长及过程类型](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-7798419837)。与同名 110 s 模态步分开。不得推广为全条件非线性结果 |
| J03、J05、Flat、Fine、Both、Cut、N100、N120、Bridge | 6 个局部静力、2 个整塔初态、1 个未平衡 | 不属于外部风震动力步。PR #64 最初七项为 W、C、K03、K05、H22、J03、J05，不能计七个整塔动力工况 |
| OpenFAST 与 BF8 | 主文 36 条整机运行风。另有 [BF8 三档风 42 项组合](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-7881318662)和[另一批 63 项单震、126 项组合](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-7974982084) | 不归入 Abaqus 原生步骤，也不与 NEW21 同名表机械相加。历史 25 m/s 有其他风荷载证据，不能据此宣称 W98 的 25 m/s 已正式求解 |

本表回答已核验的工作量。场址选波、方向诊断、局部应力网格依赖及材料非线性仍按各自研究问题审查。没有从原生完成标志推断结构安全，也没有将归档、提取、重复抽帧、同幅值的复制或失败重试计作新结果。
