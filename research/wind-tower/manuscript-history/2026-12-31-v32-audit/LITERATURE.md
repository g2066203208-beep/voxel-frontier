# 相近研究与 V32 的贡献边界

2026 年 12 月 31 日。逐项对照[原稿](https://github.com/g2066203208-beep/voxel-frontier/tree/6f2d190434a652b4a2ca68ef72d0c3c71cf538b0/research/wind-tower/manuscript-history/2026-12-30-hybrid-tower/source)、[第 6.2 节所据复算材料](https://github.com/g2066203208-beep/voxel-frontier/tree/6f2d190434a652b4a2ca68ef72d0c3c71cf538b0/research/wind-tower/manuscript-history/2026-12-30-hybrid-tower/results)和原文版面。下文中方括号编号沿用 V32。搜索记录见 [search_queries.tsv](search_queries.tsv)。记录检索词供复查，不用搜索命中条数评价创新。搜索覆盖公开期刊、出版社、会议文集、机构网页、Consensus 和已有论文库。没有封闭学位库的全量访问权，结论限于所列证据。

## 一、最接近的中文研究到底做了什么

**邢国华、任泽鹏、苗鹏勇、葛一鸣、黄娇，2025。** [风-震耦合作用下钢-预应力混凝土混合塔筒动力响应特征与结构优化](https://doi.org/10.3969/j.issn.1001-0505.2025.03.011)，东南大学学报（自然科学版），55(3)，716–725。V32 书目 [113] 原记录只核题名，本轮核读期刊原版 10 页。文件 SHA-256 为 `5f151bccd6e39a09a77af89173373c64395d9046b6df6f8c8ca1cf4559460daa`。不转存期刊全文。

| 原版位置 | 原文工作 | 本文与之关系 |
|---|---|---|
| 第 716–718 页，图 1、表 1–2 | 在役 4.55 MW 机组，轮毂高 160 m。TD2 位于混凝土塔段内，C1 位于其上。钢转换段在 TD3 上方。采用混凝土损伤塑性、体外预应力和塔顶集中质量 | 同属高耸混塔。不能把该文 TD2 至 C1 等同于本文 112 m 钢混交界。本文的 C31 是混凝土顶节，编号含义不同 |
| 第 718–719 页，式 1–5、图 4–5 | 谐波合成顺风与侧向扰动，塔身分 36 个加载点。两条实测地震记录和一条人工波。施风 20 s 后在同一方向施加地震，侧向风在另一水平方向 | 同步叠加、设定地震到达时刻、比较方向影响已有先例。本文按已有风、双水平地震和不同起震位置构造候选，重点在如何选择复核时段 |
| 第 719–722 页，图 6–11、表 5 | 对比单风、单震及风震的沿高响应、塔顶和薄弱段时程、应力与损伤 | 沿高响应和薄弱段定位属于导师要求的基础工作。不能仅凭增加风速或换用更大机组主张方法创新 |
| 第 722–724 页，表 6、图 12–14 | 用超高性能混凝土替换薄弱段材料，在不利组合下检查位移、加速度、钢筋应力和混凝土损伤。改后该区仍需关注 | 论文已有局部材料替换前后对照。本文增强证据在不同内力变化怎样抵消厚度收益，以及同一片板上不同评价量为何给出不同结论。线性应力不能用来宣告开裂或倒塌 |
| 第 724–725 页，结论与引文 | 侧向扰流、薄弱区与材料改进为结论主线 | 建议把 [113] 前移至第 1.2 节或同步引入第 4.4 节，并在第 5.4.8 节对照构造差异 |

另核对[31]李泽宇《预应力混凝土-钢混合风电塔架结构优化及性能分析》，湖南大学博士论文，2024，原 PDF 第 160–161 页，印刷第 148–149 页。该文给出加速度放大系数沿高最大位置约为塔高的 2/3，研究塔架的主要地震破坏形式为钢塔段底部屈曲。放大系数、绝对加速度包络和峰值出现时刻的定义不同。该文可支持选取钢塔底节作为重点部位，不能替代本塔的屈曲验算。文库哈希与 V32 核读记录一致。

## 二、相近方法逐项对照

| 可核先例与取证层次 | 已有结论或方法 | 对 V32 的约束 |
|---|---|---|
| [Muskulus，2015，Energies，原文图示](https://www.mdpi.com/1996-1073/8/12/12414)，[51] | 用轴力与弯矩的联合极值评价风机支撑结构，讨论各自极值拼接的局限 | 同时刻内力的必要性已有明确依据。第 4 章应进一步解释向量夹角和不同读数间隔造成的遗漏 |
| [Stammler 和 Schleich，2025，Wind Energy Science，全文](https://wes.copernicus.org/articles/10/813/2025/)，[52] | 按多维载荷分箱，压缩变桨轴承与轮毂有限元计算所需荷载，核查应力幅分布 | 分布误差与逐项峰值最大低估率属于不同目标。不得拿两篇的百分数作精度排名 |
| [Karaca 和 Onur，2026，Aerospace Science and Technology，摘要与方法概述](https://doi.org/10.1016/j.ast.2026.111826)，原 125 条中未列 | 飞机多测站取一维极值和二维凸包，按相似阈值形成覆盖组，用整数规划求最少代表工况 | 工程荷载中用集合覆盖求最少代表样本已有先例。本文的特定条件是连续乘数、同一时段内多速率读取、预应力保留、逐项有界及下界核对 |
| [Nanongkai 等，2010](https://doi.org/10.14778/1920841.1920980)、[Chester 等，2014](https://doi.org/10.14778/2732269.2732275)、[Agarwal 等，2017，SEA，摘要](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.SEA.2017.7) | 在连续权重下用小子集保留效用最大值或前若干名，限制相对损失 | 二次式写成系数与 (1,r,r²) 的内积即可看出亲缘。本文另有分组成本、多个不同响应、可能带符号的系数和受限参数曲线。不能把相对误差或二次表示本身列为原创 |
| [Dong 等，2025，Buildings，第 19–20 页](https://www.mdpi.com/2075-5309/15/20/3786)，[5]。[张玉红等，2026，摘要](https://www.tynxb.org.cn/CN/10.19912/j.0254-0096.tynxb.2024-2428)，[44] | 钢转换段抗滑受摩擦、预应力损失、接触面积等影响。另有锥直变截面局部模型研究横缝、纵缝与连接件 | 预应力敏感性、整体至局部建模、接触本身已有研究。本文须分别标明钢混界面、混凝土水平接缝及固定连接假定 |
| [Tran 等，2022，Energies，图 8](https://www.mdpi.com/1996-1073/15/23/8967)，[41]。[Tang 等，2026，Ocean Engineering，摘要](https://doi.org/10.1016/j.oceaneng.2026.126811)，后者原 125 条中未列 | 前者讨论 L 形环法兰和螺栓的厚度效应。后者由平衡条件计算钢筋混凝土过渡环的截面弯矩，并用有限元验证 | 加厚、换材、从截面内力出发均有先例。钢环板与钢筋混凝土转接环的构造不同。第 5 章适合给出应力分解和区域性重分配，不能直接照用他人的厚度公式 |
| [应力线性化研究，Figueiredo 与 Mattar Neto，原文](https://bjrs.org.br/revista/index.php/REVISTA/en/article/download/1572/674/7985)，[64]。[Kirsch 与 Papalambros，几何变化结构重分析](https://doi.org/10.1007/s366-001-8302-9)，[58] | 厚向膜、弯曲项分离及改尺寸后的结构重分析都有基础理论 | 弯曲应力随截面模量的变化是经典力学。能独立检验的贡献是同位置、同平衡态的变化量及相互抵消程度 |
| [Peherstorfer 等，2020](https://doi.org/10.1137/19m1307391)、[Ettehad 与 Foucart，2021](https://doi.org/10.1137/20m1328476)、[Aggarwal 等，1985](https://doi.org/10.1145/323233.323271)、[Klimenko 与 Raichel，2021，会议摘要](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.FSTTCS.2021.26) | 稀疏重建、误差传播、嵌套多边形和最少顶点逼近均有先例 | 可对照的是校准帧的正反方向共用一次读取，已取帧锁定或允许重选的成本差别。降低几何放大上界不能保证每个受力区域的真实误差都降低 |

## 三、最需要补的比较

1. 五项联合选时应同时列出粗帧法原预算、同总预算和逐工况同预算。只有前后都使用相同资源的比较，才足以分开数据间隔与多读时段的作用。入选段数减少不代表前置时程计算或求解成本同步减少。
2. 单一厚度变化按同一条截线分解后，仍须看恒厚区面积和全板局部峰值。由响应反算的 103.844 mm 是计算扰动量。工程尺寸、构造可行性与安全判据另有要求。
3. 静力修正需与分量修正、直接沿用和全板修正同表报告。把整条荷载留出与从同一条时程另选两帧分开。若更简方法更准，报告反例。
4. 暂不支持“首次风震组合”“首次提出代表集”“首次发现加厚有局限”“普适最优改型”等措辞。上述文献也未直接确立 V32 整套构造已被等价发表。本轮为专业对照，不是机构出具的查新证明。

## 四、两篇用于限定计算适用范围的检索结果

检索编号仅在本节使用。分开计算两种激励后合并其效应已有风机文献实例 [1]。运行状态下地震可能改变气动力，解耦处理需限制适用范围 [2]。这些研究不提供本项目的概率或设计分项系数。

[1] Alberto Maria Avossa, Cristoforo Demartino, Francesco Ricciardelli. [Assessment of the Peak Response of a 5MW HAWT Under Combined Wind and Seismic Induced Loads](https://consensus.app/papers/avossa-demartino-assessment-of-the-peak-response-of-a-5mw-hawt/w:17e2d08c-7761-4e91-b2f9-84692fee009c/?utm_source=chatgpt). The Open Construction and Building Technology Journal, 2017, 11, 441–457. [DOI 10.2174/1874836801711010441](https://doi.org/10.2174/1874836801711010441). 检索页被引 14 次，核至摘要。

[2] Renqiang Xi, Piguang Wang, Xiuli Du, Chengshun Xu, Junbo Jia. [Evaluation of an Uncoupled Method for Analyzing the Seismic Response of Wind Turbines Excited by Wind and Earthquake Loads](https://consensus.app/papers/xi-wang-evaluation-of-an-uncoupled-method-for-analyzing/w:947eb941-1636-4375-9719-ba73241dabe7/?utm_source=chatgpt). Energies, 2020, 13, 3833. [DOI 10.3390/en13153833](https://doi.org/10.3390/en13153833). 检索页被引 8 次，另核[期刊原文](https://www.mdpi.com/1996-1073/13/15/3833)。被引数随数据库和时间变化，不作评分。

[View these results in Consensus](https://consensus.app/quick/?q=Can+simultaneous+wind+and+earthquake+loads+on+wind+turbine+towers+be+screened+using+time+histories+and+load+envelopes+to+bound+peak+bending+moment+and+stress+errors%3F&utm_source=chatgpt)
