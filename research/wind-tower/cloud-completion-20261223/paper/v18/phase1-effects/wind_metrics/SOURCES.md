# 原文核读、适用范围与数据来源

文献代号 W1 至 W5 仅在本目录内使用。并入学位论文时按全篇首次引用次序重排。

[W1] ROBERTSON A N, SHALER K, SETHURAMAN L, et al. Sensitivity analysis of the effect of wind characteristics and turbine properties on wind turbine loads[J]. Wind Energy Science, 2019, 4: 479–513. [原文及 DOI](https://wes.copernicus.org/articles/4/479/2019/)，DOI 10.5194/wes-4-479-2019。第 2.2 节用多个湍流种子区分参数效应和风场波动，并另行研究种子数收敛性。第 3.2 节对参数逐一扰动，采用基本效应法筛选。本文仅借鉴风速分层和多种子分析思路。当前没有连续参数空间采样与收敛试验，不能称为完整的 Morris 法或全局敏感性分析。

[W2] SHALER K, JONKMAN J, BARTER G E, et al. Loads assessment of a fixed-bottom offshore wind farm with wake steering[J]. Wind Energy, 2022, 25(9): 1530–1554. [原文附录 B 末段](https://onlinelibrary.wiley.com/doi/10.1002/we.2756)，DOI 10.1002/we.2756。作者在两种控制策略的比较中沿用相同随机种子，且指出增加种子可减小随机不一致性。这里用于说明将种子作为配对区组的理由。其对象是海上风场尾流控制，不能用来证明本研究偏航角的选取、样本数足够或设计工况合规。

[W3] BLAND J M, ALTMAN D G. The use of transformation when comparing two means[J]. BMJ, 1996, 312(7039): 1153. [原文](https://www.bmj.com/content/312/7039/1153)，DOI 10.1136/bmj.312.7039.1153。正文后半段解释对数尺度上均值差经反变换后得到几何均值之比。本文对同种子对数差逐对等权平均，使用该恒等式，不沿用原文临床数据或分布假定。

[W4] COLE T J. Sympercents: symmetric percentage differences on the 100 log(e) scale simplify the presentation of log transformed data[J]. Statistics in Medicine, 2000, 19(22): 3109–3125. [PubMed 记录](https://pubmed.ncbi.nlm.nih.gov/11113946/)及[全文](https://gwern.net/doc/statistics/order/comparison/2000-cole.pdf)。第 3 节和讨论区分对数差与普通百分比。本文的对数比不带百分号，表内变化率均使用 100[exp(平均对数比)−1]，没有用 100 倍对数差近似。偏航影响接近或超过一倍时，两种写法差异很大。

[W5] KAPOOR A, OUAKKA S, ARWADE S R, et al. Hurricane eyewall winds and structural response of wind turbines[J]. Wind Energy Science, 2020, 5: 89–104. [原文](https://wes.copernicus.org/articles/5/89/2020/)，DOI 10.5194/wes-5-89-2020。表 3 前后分别说明基准、风向随高度变化和偏航失配的设置，表 4～8 分别评价多种响应。文中强风工况采用顺桨空转，偏航失配代表快速风向变化。本研究为锁定转子、固定正负偏航，借鉴分指标比较及以参照工况归一化的思路，不借用该文增幅或风场参数。

## 生成与映射证据

固定仓库版本为 [c16e6a6](https://github.com/g2066203208-beep/voxel-frontier/tree/c16e6a6cc4c60af19f6ab3ccf1637ebba69638fb/research/wind-tower/cloud-completion-20261223/openfast/iec-expanded)。该版本用于回读历史来源。本地 W98 三包的生成工作流为 [51505558465](https://github.com/g2066203208-beep/voxel-frontier/actions/runs/51505558465)，提交 0e6ca167273e3fe0691f327e97702b3cd2ad7b54。核查的依据是逐案 BTS 与映射输入 NPZ 的完整 SHA-256 一致。

- [candidate_matrix.csv](https://github.com/g2066203208-beep/voxel-frontier/blob/c16e6a6cc4c60af19f6ab3ccf1637ebba69638fb/research/wind-tower/cloud-completion-20261223/openfast/iec-expanded/candidate_matrix.csv#L281-L325) 第 281～286、296～325 行可查工况编号、种子、风模型、偏航与幂律指数。25 m/s NTM 的额外候选 7～15 不在本次 W98 映射结果内，不加入统计。
- [prepare_matrix.py](https://github.com/g2066203208-beep/voxel-frontier/blob/c16e6a6cc4c60af19f6ab3ccf1637ebba69638fb/research/wind-tower/cloud-completion-20261223/openfast/iec-expanded/prepare_matrix.py#L39-L65) 第 39～65 行写入 RandSeed1、8°上倾角、幂律指数、ScaleIEC 等输入参数，检查 IEC Kaimal 模型、51×51 网格、0.05 s 步长和 700 s 分析时长。输入模板标签为 1-Ed3。该标签不能作为现行标准设计验收的依据。
- [run_operating_case.py](https://github.com/g2066203208-beep/voxel-frontier/blob/c16e6a6cc4c60af19f6ab3ccf1637ebba69638fb/research/wind-tower/cloud-completion-20261223/openfast/iec-expanded/run_operating_case.py#L47-L88) 核查 TurbSim 正常终止、OpenFAST 前后 BTS 文件摘要和 150 通道映射输出，明确 25 m/s 为运行边界的诊断输入。[25 m/s 各例回执](https://github.com/g2066203208-beep/voxel-frontier/tree/c16e6a6cc4c60af19f6ab3ccf1637ebba69638fb/research/wind-tower/cloud-completion-20261223/openfast/iec-expanded/priority-results/51299767705/old-sweep-receipts)显示两组均用 20261124、104729、130363、155921、181081、206369，NTM 与 ETM 的模板和 BTS 摘要不同。仅以同种子区组配对，不能声称同一时程或相位完全一致。
- [40、50 m/s 的种子 1 负偏航](https://github.com/g2066203208-beep/voxel-frontier/tree/c16e6a6cc4c60af19f6ab3ccf1637ebba69638fb/research/wind-tower/cloud-completion-20261223/openfast/iec-expanded/priority-results/51299767705)与[种子 1 正偏航](https://github.com/g2066203208-beep/voxel-frontier/tree/c16e6a6cc4c60af19f6ab3ccf1637ebba69638fb/research/wind-tower/cloud-completion-20261223/iec-wind-audit/parked-supplement-results)分别来自 51299767705 和 51240342314。早期正偏航回执未直接记录种子号，用候选矩阵和同风速负偏航实际 BTS 摘要交叉确认。没有混用 ewm-fresh-results 中散列不同的另一批数据。
- [种子 2～6 的逐案回执](https://github.com/g2066203208-beep/voxel-frontier/tree/c16e6a6cc4c60af19f6ab3ccf1637ebba69638fb/research/wind-tower/cloud-completion-20261223/openfast/iec-expanded/sixseed-results/51336939541)与候选矩阵确认停驻风两档使用相同的种子编号序列 20261222、104729、130363、155921、181081、206369。各速度内部同种子的两侧实际 BTS 相同，两侧映射荷载摘要不同。风速之间的实际 BTS 各不相同，不能将两档的对数效应量合并成八个同分布独立样本。
- 本地 W98/17735565958/prepare_native.py 第 208～229 行对各通道按已有系数、原力臂及截面基点归算。基底取全塔，112 m 取 RNA 及第 32 环段起的上部荷载。每个时刻先合成水平弯矩向量，再取时程模的峰值。只取 wind_screen.csv 的 base_Mh_peak_Nm 和 joint_Mh_peak_Nm，不用表中 BF8 降阶响应。
- 36 份原回执的项目内相对路径、Git blob、种子、全部 BTS 和输入摘要收录在 receipts.json。此处核的是回执与输入清单的一致性，未重新下载大型 BTS 或重新运行风场。历史结果中 12 份停驻风场各供两种偏航使用，12 份运行风场各用一次，共计 24 份不同 BTS。风场文件个数不等于独立的结构响应试验次数。
