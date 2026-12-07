# V27 接缝张开主线创新性对照（2026-12-07）

## 结论
目前有两个可继续验证的核心贡献候选：动力条件下控制接缝识别，以及同一同期截面内力下局部模型对接触面积和最大开口的不同预测误差。相同有效预压力下筋束配置影响接缝张开为待验证的第三候选，不是已完成结果。

## 已有研究与边界
- 丁力等，《基于Pushover方法的风电混合塔筒失效过程分析》，水力发电2026(9):91–98，[国家科技期刊平台](https://coaa.istic.ac.cn/openjournal/periodicalArticle/0120260903806014)。静力推覆中首次脱开发生于塔高59.5%处，脱开面积50%时达到最大承载能力；故不能声称中部先脱开是首次发现。区别应检验动力输入导致的控制位置及其变化。
- Huang等，[Computational Study of Steel–Concrete Hybrid Wind Turbine Tower Seismic Performance](https://doi.org/10.1080/13632469.2022.2121789)：已有接缝开闭梁模型及有限元校核；不能以地震开闭模拟本身为创新。
- Li等，[Experimental and two-scale numerical studies on the behavior of prestressed concrete-steel hybrid wind turbine tower models](https://doi.org/10.1016/j.engstruct.2023.115622)：已有双尺度建模；不能以整塔—局部建模本身为创新。
- Wang等，[Lateral load behavior of prestressed segmental concrete towers with hollow tapered geometry](https://doi.org/10.1016/j.tws.2025.112914)：已有沿高张开、局部响应和整体刚度分析。
- [Compression-bending behavior of thin-walled prestressed concrete tower with horizontal joint for wind turbines](https://doi.org/10.1016/j.tws.2025.113154)：已有预应力对张开及承载力的影响。
- 孟亮等，[风电混塔筒节脱开面积和接触应力算法探讨](https://doi.org/10.19912/j.0254-0096.tynxb.2025-1007)：已有接触传力及脱开面积计算方法。
- [Research on the dynamic response and disaster-resistance performance enhancement of hybrid tower under strong wind and earthquake](https://doi.org/10.1016/j.rcns.2026.03.002)：已有风震响应与预应力改善混凝土拉应力研究。
- [Experimental study of glued horizontal joints in prefabricated hybrid wind turbine towers under extreme bending-torsion ratios](https://www.sciencedirect.com/science/article/pii/S0141029625024137)：已有两节局部模型；胶接缝与干接缝不同，全文访问未成功，不可断言其未研究截断误差。
- [Finite element simulation and sensitivity analysis of concrete wind turbine tower with horizontal joint defects and production defects](https://www.sciencedirect.com/science/article/pii/S2352012426022368)：已有四节局部模型及缺陷敏感性研究。

## 已有结果与后续验证
1. V27第6.1节：低预压短时纯风，61.88 m接缝达到相对初始接触面积损失1%阈值比最低缝提前0.617/0.625 s。该阈值不是物理首次分离。需在设计预压、不同风种子、地震记录和输入方向下复核各缝开口时程；两次算法作业不是独立随机样本。
2. V27第6.2节：61.88 m缝5 s同期轴力/双向弯矩，整塔最大开口0.852 mm，局部模型半长0.91 m时0.475 mm（相对误差-44.25%），半长2.73 m时1.375 mm（+61.38%）。短局部模型接触面积50.00%，整塔50.55%，差0.55个百分点。需要控制网格、预应力传递、端部边界和截面内力分配，扩大位置/时刻/工况样本，不能声称通用适用范围。
3. 固定总有效预压力、改变筋束面积的整体降阶结果已经有，实际接缝非线性开口尚未计算完成。需分别控制初始预压力、筋束面积、材料与锚固边界，检验张开规律。不得把总预压力影响、筋束配置排序或普通参数扫描单独宣称新理论。

本轮依据公开期刊摘要及可访问页面，未全面逐篇全文审查，不证明全球首创。不修改正式论文数据或题名。
