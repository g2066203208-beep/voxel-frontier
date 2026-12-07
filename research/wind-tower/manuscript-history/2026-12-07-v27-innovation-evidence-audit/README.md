# V27研究贡献含金量复核（2026-12-07）

依据 main 在线稿 blob d814235a6bfc8aefd638f0038007d4eed28eb875，第6.2节两项研究贡献；本次重新检索公开出版页面，不是全球穷尽或全文系统综述。

## 现有贡献1：固定有效预压力的筋束配置排序
评级：普通参数对比至初步工程研究，不宜作为水平接缝题名下首要创新。
已完成：旧模态子空间内的筋束质量、材料及几何刚度更新和输入/评价指标敏感性；尚无相应正式预压接缝时程及完整非线性平衡。
对照：
- [Structural Behavior Analysis of UHPC Hybrid Tower for 3-MW Super Tall Wind Turbine Under Rated Wind Load](https://doi.org/10.1186/s40069-022-00542-8)：已有预应力对应力及位移影响。
- [内置预应力钢绞线的分片式钢混塔筒的非线性力学响应](https://jst.tsinghuajournals.com/article/2025/4373/1753317510293-1081485322.htm)：已有预应力模拟及非线性风载分析。
- [Research on the dynamic response and disaster-resistance performance enhancement of hybrid tower under strong wind and earthquake](https://doi.org/10.1016/j.rcns.2026.03.002)：已有调节预应力改善罕遇地震拉应力。
- [Seismic performance of self-centering prestressed concrete wind turbine towers with friction dampers](https://www.sciencedirect.com/science/article/pii/S2352012426016607)：已有预压力与钢绞线数量参数研究；构造不同。
- [Optimised 170 m Prestressed Concrete Support for 20 MW Nearshore Wind Turbines on the Brazilian Coast](https://www.mdpi.com/2076-3417/16/23/11932)：已有筋束数量、材料用量、极限状态设计优化。

## 现有贡献2：局部模型截断对最大开口预测影响
评级：有定量发现，但未形成经过验证的误差控制方法。0.91 m半长局部模型接触面积50.00%，整塔50.55%，最大开口0.475/0.852 mm（-44.25%）；2.73 m半长局部模型接触面积47.44%，开口1.375 mm（+61.38%）。仅低预压短时纯风，同期截面合力局部对照，非实测。不同边界、内力分配和截断长度须独立控制。不能宣称普适规律。
对照：
- [Li等双尺度模型](https://doi.org/10.1016/j.engstruct.2023.115622)：缩尺试验、纤维梁/实体、双尺度精度效率对照；不是首次整塔局部分析。
- [混塔双尺度模型验证与局部预应力损失研究](https://doi.org/10.19912/j.0254-0096.tynxb.2024-1386)：已有缩尺试验验证双尺度模型。
- [Abaqus Submodeling](https://docs.software.vt.edu/abaqusv2026/English/SIMACAEANLRefMap/simaanl-c-submodeloverview.htm)：截断边界位置影响精度、圣维南原理及代表性整塔网格对照属通用技术知识。
- [Wang等侧向受力研究](https://doi.org/10.1016/j.tws.2025.112914)：已有沿高开口、局部曲率及整体刚度联系。
- [Peng等脱开范围及接触应力计算](https://doi.org/10.1002/tal.70169)：已有截面脱开范围及接触应力查表法。
- [水平接缝偏压性能](https://www.sciencedirect.com/science/article/pii/S2352012426018199)：六试件、有限元、临界偏心及设计方法。
- [张开水平接缝受弯机理与极限承载力](https://doi.org/10.1016/j.istruc.2026.112527)：已有接缝开口至破坏理论与计算。
- [Ren等压弯扭强度预测](https://doi.org/10.1016/j.engstruct.2026.123913)：循环试验、有限元、相互作用关系及强度计算。
- [圆环干接缝组合效应新解析模型](https://doi.org/10.1002/suco.202400194)：已有弯剪扭组合模型。
- [干接缝组合加载试验](https://doi.org/10.1002/suco.202300873)：明确重点抗扭承载力，整体开闭行为不在该文范围。

## 第6.1节附加发现
61.88m缝1%相对接触面积损失阈值比最低缝提前0.617/0.625s；同一低预压风输入、两个算法，不是独立随机样本，不等于真实首次分离。
- [丁力等Pushover](https://opaj.napstic.cn/periodicalArticle/0120260903806014)：静力首次脱开位置59.5%塔高，故中部先脱开不是新发现。
- [Huang等抗震研究](https://doi.org/10.1080/13632469.2022.2121789)：已有接缝开闭梁模型和地震时程。

## 优先研究建议（非已完成创新）
1. 正式预压非线性模型、多输入及方向，比较传统截面脱压指标与30道干缝真实数值开口、脱开面积时程，检验关键接缝筛选是否漏判；经典脱压条件不是原创。
2. 整塔与局部的同期内力、位移边界对比，控制预压传递、边界、网格、截断长度，分别量化最大开口、脱开面积误差，使用独立工况检验是否形成可复用的误差控制方法。若不能，保留为数值敏感性分析，不声称新方法。
3. 固定预压力筋束面积仅作为影响因素；不强行凑三项创新。先验证，再定贡献。无实验时可用公开试验独立校核，不能把整塔数值结果当实验真值。

未改在线稿。不能宣称全球首创或期刊录用。
