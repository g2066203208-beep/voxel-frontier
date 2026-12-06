# 第四、第五章证据对照与修订依据（2026-12-06）

本轮只修改在线稿的术语、标题与验证范围。不修改数据、曲线、图像文件或公式。

## 第四章
- 李万润、范科友、杜永峰，《工程力学》2023，40(4)：193–204、256。[公开原文第3节](https://pubs.cstam.org.cn/data/article/em/preview/pdf/2021-0817.pdf#page=10)。参考其区分地震动输入时刻与响应最大值的叙述，不套用其叠加方法或统计时段。
- Wang 等，Resilient Cities and Structures 2026，5(2)：47–64。[论文](https://doi.org/10.1016/j.rcns.2026.03.002)。参考按响应量分开报告极值；不将其分析当作本研究的试验验证。
- [GeoNet 3468635](https://www.geonet.org.nz/earthquake/3468635) 和 [2013p543824](https://www.geonet.org.nz/earthquake/2013p543824) 与本文表3-16的 CACS、PFAS记录相对应。编号用于图表、原始记录和作业的追溯，不代替正文的事件和台站名称。
- Fürll 等[研究](https://doi.org/10.1002/suco.202300873)以切向位移辨识扭转滑移；Peng 等[研究](https://doi.org/10.1002/tal.70169)按圆环截面压弯分析法向脱开和接触压力。本文的1%接触面积损失只是沿高比较阈值，并非二者给出的滑移、开裂或失效判据。
- 低预压纯风试算的两组归档标识分别为 R57_PT_RETRY（表4-9及接触面积越限，到4.960311 s）与 R57_IMPACT_A（表4-10、4-12使用的5.000 s同期整塔结果）。保存帧不完全同步，不能将计数差单独归因于算法，也不外推到设计预压完整联合工况。

## 第五章
- [Dassault Systèmes SIMULIA fe-safe 教程106](https://docs.software.vt.edu/abaqusv2024/English/FesafeTutorialsPdf/FesafeTutorials.pdf#page=76)给出从Abaqus ODB读取数据并定义疲劳载荷序列的工具流程。教程的材料算法和参数不直接移植。
- Zhao 等[工程原文](https://doi.org/10.1155/2023/1100725)以应变重构焊接热点应力，结合风况权重评价长期损伤；Qu 等[论文](https://doi.org/10.3390/buildings16193854)为预应力筋、混凝土分材料汇总提供参考。均非本项目已完成的计算。
- [36组归档整机数据](../../../public/thesis-studio/wind-figures/historical-control/receipt.json)与[ERA5数据回执](../../../public/thesis-studio/figure-audit/R53/receipt.json)分别支持载荷统计和风况权重。[全长风震诊断输入回执](../../../public/thesis-studio/inp-archive/R55_FULL_WIND_EQ_DIAGNOSTIC/receipt.json)明确为未运行的输入包，不是求解完成的ODB或疲劳损伤输出。
- 定稿所需的新证据：逐工况核实完整ODB及固定材料点应力时程；保留一个代表工况的损伤算例、材料曲线和参数出处；再对全部评价工况计算并按覆盖完整且定义明确的风况权重汇总。未验证的年损伤和寿命不填报。
