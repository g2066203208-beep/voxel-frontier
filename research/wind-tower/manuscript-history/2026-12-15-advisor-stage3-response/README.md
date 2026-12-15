# 导师第三阶段：真实截面荷载、运行状态及条件风况分析

## 源数据及计算身份
- `research/wind-tower/experiments/T071/T071_31SEG_GEOMETRY_REBAR_BASELINE.csv`，commit 60036eacd08f0f2a1d82b880f01dbc2030adf3e3，blob dff6e86d822dd5cc7dac971bb093aa6d9b8352dd
- `research/wind-tower/experiments/T072/T072_U09p343881_ETM_S06_31SEG_SAME_TIME_ACTIONS.csv`，commit 60036eacd08f0f2a1d82b880f01dbc2030adf3e3，blob 2f78ae6a2e99805297fecef85c119b8cbcbd910d
- `public/thesis-studio/wind-figures/historical-control/statistics.csv`，commit 6f7637289c28cbacc12db2243b8a6bdd30ac8827，blob acba3e31c175b750ea7b2067b183a2f64092e24f
- `public/thesis-studio/primary-data/era5-wind-bins.csv`，commit 6f7637289c28cbacc12db2243b8a6bdd30ac8827，blob 1bae743b385d4f24c8b5af3e0b445aae30d40c6f
- `research/wind-tower/he-response-reproduction/mass-and-stiffness/models.csv`，commit 6f7637289c28cbacc12db2243b8a6bdd30ac8827，blob 7498e3a41ed31917ca661a0e0f9486fe498d1dfb
- `research/wind-tower/he-response-reproduction/mass-and-stiffness/alternative.csv`，commit 6f7637289c28cbacc12db2243b8a6bdd30ac8827，blob d679e7739c5d21edbb3f1e8cb12d2d3352e8b1ca
- `research/wind-tower/he-response-reproduction/mass-and-stiffness/rna_mass.csv`，commit 6f7637289c28cbacc12db2243b8a6bdd30ac8827，blob d326ced18b255609dfa14748ae2049eaf61f73a0

T072既有来源校验报告：research/wind-tower/experiments/T072/T072_S06_LOAD_VALIDATION_REPORT.md；158 m OpenFAST模型，U09p343881_ETM_S06，100–700 s、0.05 s，31段各12001点。使用已归档每段M/V/T/N控制时刻的同截面配对力，不混合独立峰值。不新增Abaqus工作。几何为He2024/T057/T053重建截面中心几何，测点与几何中心最大差0.070110m，不将两者称为同一精细模型。圆环A=π(D²−d²)/4，I=π(D⁴−d⁴)/64，Z=2I/D。M/Z为名义弯曲需求；N/A为名义压应力；M/Z−N/A为未计PT和配筋的轴弯名义应力，不是实际材料应力。所有单位kN/kN·m换算至MPa时除1000。不同段控制时刻不同。

## 真实新计算结果
- 底部z=1.76m，M=340.24 MN·m，Z=13.512m³，M/Z=25.18MPa。
- CSEG_17，z=60.03m，M=212.18 MN·m，Z=7.683m³，M/Z=27.62MPa，为31段最大名义弯曲需求；同截面同一时刻N=15783.74kN，M/Z−N/A=25.01MPa。该值不是混凝土真实拉应力。
- 顶部混凝土测点z=110.53m，M/Z=13.91MPa。该测点低于112m过渡位置，不评价法兰局部破坏。
- 独立扭矩控制时刻的圆环名义扭剪需求T/(2Z)最大于CSEG_28，z=100.09m，2.23MPa；非与弯矩峰值同刻，未在正文作承载力结论。
- 36工况控制器输出真实组统计：RotSpeed、BldPitch1、GenPwr、RtAeroCt、Wind1VelX；每组六种子，均值等权。19.202m/s ETM瞬时最大风速36.05m/s，最小发电功率2431.50kW；不是独立停机EWM。没有新OpenFAST求解。
- 2005–2025年184080小时风样本；按整米边界分组。假设事件到达率1/475 a⁻¹、风况独立、20a，采用1−exp(−20q/475)。真实风频率与假设事件率分别记录，不推定真实场址联合概率、机组状态或极端风危险性。
- 恢复既有140单元独立梁模型及RNA平动广义质量研究，明确静力标定和非唯一性，未重复计算原生模态。

## 新地震记录获取尝试
查阅 GeoNet NZSMDB https://www.geonet.org.nz/data/supplementary/nzsmdb ，官方公布756条工程分析候选三分量记录；来源文献及场地信息须按提供方规则使用。直接链接 https://static.geonet.org.nz/info/resources/applications_data/earthquake/strong_motion/ForStructuralAnalyses.zip 通过网页访问失败；本计算容器请求 https://api.geonet.org.nz/intensity/strong/processed/2016p858000 返回DNS解析失败。ESM Event-Data入口 https://esm-db.eu/esmws/eventdata/1/ 已确认。未取得任何新波形，不虚构记录或判定高强度波组完成。两分支树清单搜索steady/uniform/sweep/parked等，找到参考输入但本批未找到可确认13档完整OUTB；未穷尽所有历史分支或二进制归档，不能断言从未计算。已有36组控制器统计、原始来源回执已恢复。

## 复算及边界
在仓库根目录运行 `node research/wind-tower/manuscript-history/2026-12-15-advisor-stage3-response/recompute.mjs`（需要两分支对应提交的Git对象）。完整数据results.json、section-demand.csv、科学曲线已写入论文3/4/5章；第二章加入既有独立对照。当前未新执行求解器、未新增真实强震波形、未完成过渡区局部破坏及结构改进。SVG未做视觉渲染；正式Word/PDF及部署未验收。
