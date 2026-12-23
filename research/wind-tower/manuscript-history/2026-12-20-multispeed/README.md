# 哪种风况控制混合塔筒的位移与加速度？

[论文 Word](v09/deliver/Thesis.docx) · [论文 PDF](v09/deliver/Thesis.pdf) · [汇报 PPT](v09/deliver/Advisor.pptx) · [汇报预览](v09/deliver/Advisor.pdf) · [导师回复 Word](v09/deliver/Advisor-Reply.docx) · [回复 PDF](v09/deliver/Advisor-Reply.pdf)

**2026 年 12 月 20 日，V31-R52-09 匿名审阅稿。** [研究问题及范围](../2026-12-20-wind-pairing/README.md) · [导师台账](../2026-12-19-advisor-scope/v08/ADVISOR_REQUIREMENTS_MASTER.csv) · [开工](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-7879489574) · [额定回放](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-7879666199) · [风场核验](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-7880374058) · [配对结果](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-7881318662) · [论文交付](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-7881438677)

## 对导师意见的落实

- A20～A23，18:56～23:32。提高风速和地震输入强度，观察不同需求是否随之增大。原 36 组整机单风有多种子统计，原 BF8 主要组合只用额定风，两者不能直接回答同一地震记录下的风况排序。按原风速样本与机组运行点，取逐时外推轮毂风速的第 95 百分位数 9.343881 m/s、额定 11.4 m/s 和历史逐时最大样本 19.20214 m/s。详见论文表 3-4。三档风速、每档两种湍流及本次配对数均为研究设计，不能归作老师指定的数值。
- A24～A27、A33。统计寿命内超越概率用于解释样本和背景风选取，组合系数按相应规范及其适用条件讨论。本文配对时从已有受风状态接入两条同步的地面加速度分量，时间历程不乘发生概率。震强研究倍率与规定烈度分列。代表场地的 6、7、8 度对比及同一 7 度的多遇、设防、罕遇对比仍按原分析报告。单条记录及有限候选集的谱差不解除。
- A29～A31、A36～A38。第四章给整体动力需求和沿高变化，第五章按完整整塔状态及同点应力解释结合部。BF8 保留的 40 个响应量为两向位移、两向绝对加速度及 36 束筋的应力增量，不能恢复法兰全部积分点。原构造与 IR120 已有单风、纯震、组合对比继续使用，不能据本次高风加速度宣称法兰应力也由它控制。未重新运行已完成的 Abaqus 计算。
- A19、A41～A44。高阶模态的同构型外部验证、选波长短周期约束、整塔沿高加速度的存储范围，均在三页回复中列明。会期和分工为提议，只在 Issue #52 交付，未向老师或群聊发送。

## 结果及物理解释

按 [42 项结果](results/pairs.csv)的共同震时段 30.000～109.995 s 比较，结构步长 0.005 s，30 阶 BF8、阻尼比 1%。先同步叠加同一时刻、同一方向或同一束筋的有符号响应，再取合量或拉应力增量的最大值。绝对加速度只计一次地面项。并行检查采用同一模型同时输入两类荷载，用另一种递推积分算法求解。[积分核验](results/verification.json)给出最大相对差 4.43×10⁻¹¹ 以内，[独立回读](results/readback.json)核对 756 个峰值和 420 行峰时分量。该检验针对数值实现，不能替代外部实测验证。

|指标|控制样本|同窗单风|组合|说明|
|---|---|---:|---:|---|
|水平相对位移 / m|11.4，1ETM，EQ05|1.8267|1.9180|同一组合加速度仅 0.9488 m/s²|
|水平绝对加速度 / (m/s²)|19.202，1ETM，EQ01|1.0000|1.1138|按各记录全长重取峰时转为 EQ07 的 1.1377 m/s²|
|筋束拉应力增量 / MPa|11.4，1ETM，EQ05|48.368|50.315|相对平衡态的最大拉应力增量|

![三档风速相对额定风速的配对峰值变化，按地震记录分列](fig/paired.png)

在所取 14 组同湍流、同地震动对照中，额定风速均控制位移和筋束拉应力增量。高风速控制其中 12 组加速度，例外是正常湍流下的 EQ04 与 EQ05。剔除任一地震记录，各指标在全部风况中的控制风况均保持不变。[逐条剔除](qa/stability.csv) · [逐项差](qa/paired.csv) · [统计方法](statistics/README.md)

1. 全组加速度包络比额定组 1.0448 m/s² 高 6.60%。若仅检查位移控制组合，所得加速度比全组包络低 14.81%。[两指标分开选样的依据](qa/controls.csv)。
2. 以控制加速度的高风 EQ01 为例，101.775 s 时风致水平加速度约为 (0.18062, −0.92345) m/s²，地震贡献为 (0.04318, −0.16767) m/s²，两方向各自同号，合量为 1.11383 m/s²。[峰时分量](results/peak_components.csv)。只比较两项独立峰值会丢失相位与方向。
3. [机组输出](mechanics/operating.csv)按 20 Hz 取同窗 1 600 点。正常湍流下，标称风速从 11.4 提高至 19.202 m/s，叶片 1 平均桨距角从 4.29° 增至 17.07°，轮毂轴向气动力均值从 1.160 降至 0.618 MN。塔身阻力与风轮推力的变化不同，不能按风速平方对整套荷载作等比例放大。单个样本的时程还受相位与控制器运行状态影响。
4. [谱强及相位检查](sensitivity/sensitivity_envelopes.csv)含 6×7×3×3＝378 项，已有额定 126 项、新增非额定基准 28 项、其他非额定后处理 224 项。前述 42 项已含在内。60 s 起震时，K2 和 K4 的位移与筋束增量均由 9.344 m/s 极端湍流与 EQ03 组合控制。换用研究谱或改变起震时刻后，额定控制位移的结论会有例外。每种风况仅一条实现，重复组合及平移不计为独立事件。

## 证据与复现

[传力基准](BASELINE.md) · [四组风场及塔身重积分](WIND.md) · [非额定运行日志](windcheck/) · [历史风数据](../2026-12-19-advisor-scope/wind_readback/README.md) · [全组载荷摘要](results/wind_transfer.json)

GitHub 研究草稿归档 `windtower-advisor-native-20261216`（ID 484239687）共新增 33 个已核对服务端 SHA-256 的文件，合计 1 428 327 902 字节。含四份原生风场和风轮运行档、塔身端力、控制器诊断及 BF8 幅值和有符号时程。归档遵循仓库权限，不把底层文件发布到工作室。见[卷序、大小、摘要及资产 ID](assets/)。单文件上传连接中断后改为二进制分卷。取得各卷后以 `python assets/assemble.py <清单路径> <下载目录>` 校验卷序、合并并核对 ZIP 及内部成员。已核对本地拼接和服务端各卷摘要，未声称逐卷回下载。

在完整检出外的独立数据目录下，按前两份说明备妥原始输入与数据。运行 [批处理](run_all.ps1) 后，按以下顺序生成统计与文稿。以下参数均为路径。仅在独立副本复现，保留已有结果。
 
- `python statistics/assess.py results qa`，`python sensitivity.py <signed> <combined_cases.csv> sensitivity`。
- `python operating.py <风场根目录> <额定两份压缩包所在目录> mechanics`，`python paired_plot.py results fig`。图的 84 个点见 [points.csv](fig/points.csv)。
- `python revise.py --results results --out v09 --date 2026-12-20 --evidence research/wind-tower/manuscript-history/2026-12-20-multispeed/v09`。重建稿件须在空输出目录，保留相邻的 V08 源文稿。新风场摘要与本次不同则不得套用本次偏差。另见 [编辑源](v09/manuscript-advisor-v31.json)、[48 处修改与新增](v09/changes.json)、[核查记录](v09/pair_review.json)。
- [印刷脚本](thesis.py)沿用原学校模板，OLD 与 OLD_JSON 指向 08 版 Word 与编辑源，TEMPLATE 指向授权模板。模板及个人信息不公开。稿件的中英文摘要各一页，六章始于 PDF 第 9、17、41、95、127、149 页，参考文献始于 151 页。以便携 LibreOffice 转 PDF。用 [proof.py](proof.py) 核对页码、书签、图表标题和文稿，查看全部页面缩略图并放大检查摘要及新增图表。目录前置页罗马数字固定，其余页码使用书签域并缓存。本次没有在 WPS 或另一台电脑上复核分页。[页码与检查](v09/print/pages.json) · [交付文件回读](v09/print/github_readback.json)。
- [会前材料](briefing.py)沿用 08 版汇报模板和十项回复结构，第 9 页更新为三档风速比较，讲者备注区分两种百分比的分母。新回复为三页专题答复，原版逐条回复及原始台账继续保留。
