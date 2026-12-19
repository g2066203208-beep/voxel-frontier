# 荷载与地震输入复核

依据[导师意见重新审定后的任务书](https://github.com/g2066203208-beep/voxel-frontier/blob/255a8f9c5ab4187ac61144dfd511aadcf413a33a/research/wind-tower/governance/ADVISOR_SCOPE_RESET_20261219.md)及路线提交 3ecba59。第三章数据底稿为 [#65 编辑源](https://github.com/g2066203208-beep/voxel-frontier/blob/255a8f9c5ab4187ac61144dfd511aadcf413a33a/public/thesis-studio/editor-data/manuscript-advisor-v31.json)。本目录只做输入核查、已存有符号分量后处理、概率分段和论文图文修订。没有新启 OpenFAST、TurbSim 或 Abaqus 作业。

## 两个最小补充

|原意及时间|论文问题|原有缺口|实际处理及验收|
|---|---|---|---|
|19:25、20:31、21:31，研究更高强度及小中大震|对同一烈度，三种地震水准如何改变塔顶需求|6、7、8度同设防已有结果，同一7度缺多遇响应|从已存 BF8 有符号时程补出7度多遇纯震、组合各一项，与同一记录的设防、罕遇对比。以归档峰值和时刻校核合成，报告短周期缺谱|
|23:32、25:19、26:14—26:23，说明发生概率和参数选择|如何用出现频率支持抽样，又保持动力事件的时程|原表3-24采用嵌套超越水准，直接相加会重复计数|拆分成3个互斥强度段和6档风速。18格权重和为1，各格年率之和等于多遇超越年率。权重仅描述条件样本构成|

## 表4-11和表4-12附近的同烈度对照

采用 [#64 的 BF8 时程及谱](https://github.com/g2066203208-beep/voxel-frontier/tree/d2eab77d4e455ed044d56fdee507ca3fe2e84160/research/wind-tower/manuscript-history/2026-12-18-followup/spec)。假定Ⅱ类场地、第一组、7度0.10g，输入谱阻尼5%，结构阻尼1%。取6 s以上等位移延拓，首阶周期6.22705 s。EQ07为归档处理后的实测双水平记录，按相同系数缩放两分量。11.4 m/s的1ETM风前史保留30 s，评价窗30.000～278.995 s，0.005 s步长，共49 800点。

[load_evidence.py](load_evidence.py)读取 histories.npz 的 T1_CD 数组，按零起始列序号取第2～5列风致位移和绝对加速度、6～9列震致位移和绝对加速度。目标工况的震致响应等于原7度罕遇分量乘两工况倍率之比，这仅对指定固定线性方程成立。分别在X与Z两向逐时合成，再取水平合量和峰值。地面运动已经计入震致绝对加速度，不能重复相加。没有重新积分旧工况，也未对风与地震合成后的峰值整体缩放。

|7度水准|相对逆调幅记录的倍率|首阶谱加速度目标/(m·s⁻²)|特征周期处拟合/目标|纯震位移/m|组合位移/m|纯震绝对加速度/(m·s⁻²)|组合绝对加速度/(m·s⁻²)|
|---|---:|---:|---:|---:|---:|---:|---:|
|多遇，新增后处理|0.68400|0.10924|36.47%|0.2428|1.8267|0.3106|0.9325|
|设防，继承|1.96649|0.31405|36.47%|0.6981|1.8565|0.8930|1.1527|
|罕遇，继承|4.41755|0.70550|40.38%|1.5683|2.1349|2.0060|2.1997|

见[数值与峰时](I7_levels.csv)、[峰时向量分解](I7_peak_vectors.csv)、[数据指纹和校验](checks.json)。多遇组合的位移峰发生在61.145 s，地震分量仅约7.84 μm。罕遇组合峰时124.985 s，风致位移向量模1.3053 m、震致0.8539 m，二者点积为正。逐样本检查罕遇组合合量后，另将设防、罕遇纯震及组合峰值与旧表回代对照，四组峰值和时刻一致。旧档只存每步36束筋应力正增量最大值，不能用该标量反推多遇同一根筋的响应。本补充只评价已有有符号分量的位移和加速度。

**适用范围**　以上仅支持单条记录首阶附近的强度与相位敏感性。波形频带、较短周期谱、方向、地基条件及气动力反馈均限制外推。在原归档11条记录、8个事件、每组7个不同事件、0.5～5倍率限制和0.1～9 s的81点上，按 [#65 的极小极大筛查](https://github.com/g2066203208-beep/voxel-frontier/blob/255a8f9c5ab4187ac61144dfd511aadcf413a33a/research/wind-tower/manuscript-history/2026-12-18-followup/independent-review/minimax_screen.csv) 核对9行最优结果，仅6度设防、6度罕遇、7度设防、8度多遇在研究偏差±20%内。52组候选乘9情景是优化规模，结果表每情景只保留一行。没有据此作原始波形、场址或规范设计验收。

## 表3-24和组合方法

采用 [#63 的年极值、条件概率和时程矩阵](https://github.com/g2066203208-beep/voxel-frontier/tree/efcbbb9f70c9d7ae820c410b6de765500eefb5bd/research/wind-tower/manuscript-history/2026-12-18-original-advisor-response)。按年度超越独立，20年内至少一次超越5年、10年返回水平的概率分别为98.8471%、87.8423%。这里的5年、10年返回风速15.77、16.39 m/s来自ERA5 **100 m逐时样本的年最大值**，不能替代10 m的10 min平均基本风速，也不直接标定轮毂处22或24 m/s模拟样本的重现期。

按建筑类示例概率63.2%、10%、2%及平稳泊松假设，年超越到达率分别为0.01999345、0.00210721、0.00040405。以三个从弱到强的阈值F、D、R对应同一单调强度指标为假设，互斥的[F,D)、[D,R)、[R,+∞)分段取相邻年率之差，最后一段保留R的超越率。这是概率示例，不要求不同记录的谱值在所有周期都具有同样顺序。

[18格明细](joint_weights.csv)中，条件权重为分段到达率乘以该风速档样本频率，再除以F的超越率。各联合年率之和为0.01999345，权重之和为1。例如9～12 m/s与[D,R)同现的抽样权重为0.4772%，其20年至少一次概率为0.1906%。表3-24的0.2358%包括罕遇事件。不同格子的20年至少一次事件可以同时发生，不能按权重相加。20 m/s以上样本为零，没有证据证明现实概率为零。模型未给出具体机组可利用率、启停与风速的条件关系、地震与风暴相关性或联合危险性曲线。

4～9 m/s背景时次最多。本文选择额定附近风样本配对地震是考虑控制状态和六种子统计下的弯矩均值，检验结构需求，不代表概率抽样的平均风险。正常湍流与极端湍流采用同一输入时钟，按确定性时程评价。未把事件概率、年超越率、建筑设计组合系数乘入风力机动力荷载。

## 输入与论文的交叉核查

[verify_inputs.py](verify_inputs.py)校验15个固定提交文件的Git对象，再读值。见[数据源SHA-256与核验输出](input_checks.json)。

- 21个年最大值重建GEV和Gumbel返回水平，六档时次数合计184 080。额定风速完整风场的两条轮毂分量序列各12 000点，正常湍流和极端湍流均值分别11.495、11.547 m/s，样本标准差2.176、3.377 m/s。
- 36组OpenFAST整机统计中，控制器与通道统计表的144项共同均值最大绝对差2.91×10⁻¹¹（各自通道单位）。两份塔底合弯矩峰值表最大差5.69×10⁻¹⁴ MN·m。复核了六组表3-9、3-20及3-25的塔底峰值均值和平均弯矩向量模均值。额定风速两类的峰值均值290.48、322.56 MN·m，高于19.202 m/s的219.17、254.73 MN·m。9.344 m/s的极端湍流第6个实现仍有最大的单次峰值。低速轴推力和塔底弯矩属于整机响应，不是施加于定姿塔筒的风轮纯气动力。
- 22 m/s两组分布外力记录各12 001个时刻、1062个候选幅值。其虚拟移动节点映射与R4高风输入的等效参考点六分量方法分开。11.4、22 m/s定时顺桨各1601点，未指认为规范紧急停机。这里核验了通道导出值、输入与结果清单，没有重新解码所有原始大型BTS或OUTB文件。
- 七波组基准研究谱复现最大绝对差5.10×10⁻¹⁰ m/s²。18份候选输入的实际倍率与拟合表逐条对应。检查了252组组合、42组纯震的参数键惟一性。较强谱时程、原生模态作业、候选输入件数不可相加为同一类求解数。
- 图3-32依据 [原始记录清单](https://github.com/g2066203208-beep/voxel-frontier/blob/255a8f9c5ab4187ac61144dfd511aadcf413a33a/public/thesis-studio/seismic-archive/second-suite/manifest.json) 核对3个固定源文件。DSLC用GeoNet校正速度，减去起始时间−5 s。Yarimca用两个AT2分量，g取9.80665 m/s²，与原文件处理一致，初速度为零，梯形积分只用于图示。四个分量PGA及PGV均与[既有核查记录](https://github.com/g2066203208-beep/voxel-frontier/blob/255a8f9c5ab4187ac61144dfd511aadcf413a33a/public/thesis-studio/seismic-archive/second-suite/qualification/qualification.json)相符。见[绘图程序](pulse_plot.py)与[来源指纹](pulse_checks.json)。不分发受限原始数据。

## 规范、文献与原始资料

编号对应重审前稿及本章[补充文献清单](references.json)。最终整书若按首次引用重新排序，以标题、条文或DOI定位。

- [嘉鱼项目公示环评第2章](https://qxb-img-osscache.qixin.com/qianlima/%E5%8D%8E%E6%B6%A6%E5%98%89%E9%B1%BC%E7%B0%B0%E6%B4%B2%E6%B9%BE200MW%E9%A3%8E%E5%8A%9B%E5%8F%91%E7%94%B5%E9%A1%B9%E7%9B%AE-%E5%8D%8E%E6%B6%A6%E5%98%89%E9%B1%BC%E7%B0%B0%E6%B4%B2%E6%B9%BE200MW%E9%A3%8E%E7%94%B5%E9%A1%B9%E7%9B%AE%E6%8A%A5%E5%91%8A%E8%A1%A8%EF%BC%88%E5%85%AC%E7%A4%BA%E7%89%88%EF%BC%89.pdf#page=22)给出拟选40台5 MW机组、160 m高度均速4.79 m/s。表中191 m风轮与研究参考机组不同。外推方法核对 [Ma 等式（1）（2）](https://wes.copernicus.org/articles/10/2965/2025/) 和 [Jourdier 式（1）（2）](https://asr.copernicus.org/articles/17/63/2020/)，风场与气动选项采用 [OpenFAST v3.5.3](https://openfast.readthedocs.io/en/v3.5.3/source/user/aerodyn/input.html)。每小时取一个风速样本与每小时平均风速的定义有别。
- [GB 50009—2012第3.1节及条文说明](https://gf.cabr-fire.com/m/article-13327.htm)和[第3.2节及条文说明](https://gf.cabr-fire.com/article-13328.htm)用于区分设计基准期、代表值、同时出现与极限状态。[GB 55001—2021第4.6.2与4.6.10条](https://gf.cabr-fire.com/m/article-42705.htm)给出基本风速时距、高度与通用系数。建筑抗震内力组合另据 [GB 55002—2021第4.3.2条及表4.3.2-1](https://gb55002.readthedocs.io/zh/latest/4.html)。
- [GB 55002—2021表2.1.2及2.2.2-1](https://gb55002.readthedocs.io/zh/latest/2.html)、[表4.2.2-1、4.2.2-2](https://gb55002.readthedocs.io/zh/latest/4.html)与 [GB/T 50011第5.1.4、5.1.5条](https://gf.cabr-fire.com/m/article-15665.htm)供构造代表场地的参考谱。核查了[城镇附录](https://gf.cabr-fire.com/article-15954.htm)和[区划图第1号修改单](https://www.xizdzj.gov.cn/uploads/20260521/43e29846f542b065b0d8d73d3af478c9.pdf)。区域参考不确定具体机位的地基类别。[NB/T 11600—2024](https://std.samr.gov.cn/hb/search/stdHBDetailedCNF?id=27F4946613AA0758E06397BE0A0A01BA)仅核对到风电场专项标准的适用范围和题录，未据此逐项验算。
- 通过本地原文核查 [IEC 61400-1:2019基础版](https://webstore.iec.ch/en/publication/26423) 第81页第11.6节，[GB/T 18451.1—2022](https://std.samr.gov.cn/gb/search/gbDetailedCNF?id=EB58F4DA9008B2A2E05397BE0A0A7D33)等同采用该基础版。地震动475年尺度与额定正常运行平均、紧急停机、空转或停驻条件分别考虑。未以少量条件组合认定符合 [2025年合并版](https://webstore.iec.ch/en/publication/111042)。[Ishihara等](https://windeng.t.u-tokyo.ac.jp/ishihara/paper/2024-1.pdf)区分机组状态与输入夹角，本文不移植其机组系数。何泽瑜[9]学位论文5.3节对4条天然波、3条人工波的分析保留背景风气动计算，与本文纯震对照有别。
- 双水平谱的定义见 [Boore 2010](https://www.ce.memphis.edu/7137/PDFs/Boore/boore2010.pdf)。基准谱长周期参数核对 [聂利英等表6](https://pubs.cstam.org.cn/data/article/eeed/preview/pdf/20220215.pdf) 中截止周期10 s、0.05g分区一列。[Shahi和Baker的分类方法](https://doi.org/10.1785/0120130191)与[DSLC](https://www.jackwbaker.com/pulse_classification_v2/6897.html)、[Yarimca](https://www.jackwbaker.com/pulse_classification_v2/1176.html)台站记录页给出的脉冲周期不等于单个原轴分量峰值。

## 复核操作

在可写副本中运行 Python，使用 NumPy、SciPy、Matplotlib。前两条命令的工作目录参数指向含原始文件、保留Git原始字节的#65仓库根目录。第二条可不传目录，按程序内固定提交下载15项公开数据。第三条从固定来源取三项记录，也接受包含这三个文件的本地目录。脚本仅写本目录下的复核输出。

~~~text
python load_evidence.py <repository>
python verify_inputs.py <repository>
python pulse_plot.py
~~~

[chapter3.py](chapter3.py) 的 apply 函数接收#65第三章原始区块。独立测试时含354块，原47项数学公式对象逐项相同，图3-1至3-41及表3-1至3-35连续。整书目录、交叉引用和排印结果由总稿统一检查。
