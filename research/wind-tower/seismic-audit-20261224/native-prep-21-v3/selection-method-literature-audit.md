# 双水平地震动选波规范与文献核查
2026-12-24。针对 NEW21 九类地震输入，不擅自改波、调幅或解锁生产求解。现有 21 条双水平实测记录、63 组候选输入及 126 原改候选保持不变。原有 16 个原生地震结果单独保留。

## 一、规范证据与适用边界
- GB/T 50011—2010（2024年版）5.1.2 及说明：https://gf.cabr-fire.com/m/article-15665.htm 。按场地、分组选择记录；平均谱在主要振型周期点统计相符（说明给出20%）；实际强震记录至少占2/3；弹性时程底部剪力单条至少65%、多条平均至少80%。多向输入说明中的1:0.85:0.65为水平主、次及竖向的通常峰值比例。不能推导出固定X、Z分量必须对同一个目标谱各自独立满足20%，也不能推导RotD50为该规范唯一指定的谱定义。建筑规范的条款不直接作为本风电塔九类研究的最终认证。
- GB 50191—2012 5.1.3：https://www.jianbiaoku.com/webarbs/book/279/919572.shtml ，公开转录对照：https://www.renrendoc.com/paper/296325325.html 。至少2组相似场地实测记录与1组拟合目标谱人工记录、平均谱统计相符及65%/80%底剪力要求。若按此条做正式工程验算，当前每组7条均为实测，不应宣称满足人工波要求；研究用天然波组不等于工程认证。正版全文仍须核对。
- GB 55002—2021 4.2.1：https://zlglpt.com/book/book_view.aspx?id=3770 ，输入激励平均地震影响系数曲线与反应谱法统计相符。
- GB 51096—2015 9.2.1、9.2.5：https://gf.cabr-fire.com/m/article-60653.htm ，引用建筑、构筑物、电力设施抗震规范；8/9度风机及基础宜考虑竖向作用。现双水平为限定研究范围，不称完整三向验算。
- GB/T 18451.1—2022 官方：https://std.samr.gov.cn/gb/search/gbDetailed?id=EB58F4DA9008B2A2E05397BE0A0A7D33 ，等同 IEC 61400-1:2019。2019版11.6与资料性附录D的公开转录：https://studylib.net/doc/28019299/iec61400-1-2019-pdf-free ，地震动按当地标准，设计组合考虑有代表性的运行载荷与475年重现水平；不把研究的九类参数情景或固定5倍、独立X/Z±20%说成IEC规定。当前合并版4.1 https://webstore.iec.ch/en/publication/111042 （2026-11勘误），未读授权全文。
- NB/T 11600—2024 官方 https://std.samr.gov.cn/hb/search/stdHBDetailed?id=27F4946613AA0758E06397BE0A0A01BA ；NB/T 10907—2021 官方 https://std.samr.gov.cn/hb/search/stdHBDetailedCNF?id=E1CE5F1D25419A1FE05397BE0A0AAD39 。均现行。可见的11600网络预览 https://www.guifanku.com/859737.html 封面仍为占位稿，拒作正式全文证据；纸质正版可通过标准销售机构或学校图书馆获取。未取得两项正式完整条文，保留局限。

## 二、同行论文中的实际选波方法（不是规范强制规定）
1. 许朝阳、纪坤、温瑞智（2021），《水平双向地震动记录选取及其敏感性分析》，哈尔滨工业大学学报：https://hit.ijournals.cn/hitxb_en/article/html/20211014 。引言及1.1、1.2：指出中国规范未严格指定双水平选波谱参数，比较最大方向、均方根和几何平均谱；双水平共用倍率，按PGA线性放缩，保持原有物理关联。其放缩范围为作者研究选择。文章不等于中国规范对RotD50作出指定。
2. 《中美抗震规范地震记录选取比较》（2020）：https://hit.alljournals.cn/html/hitxb_cn/2020/10/20201008.html 。结论指出中国规范缺乏明确可操作的双向选波方法，比较美标最大方向谱和国内相对误差规则。支持区分双向研究诊断与法定验收。
3. 申彦利、成建虎、张炜洁（2024），《基于IDA的钢-混凝土混合风电塔筒地震易损性分析》，地震研究47(4):627–634，https://dzyj.paperopen.com/upload/html/202404014.html 。3.1从PEER 80条按主要模态周期差异筛出20条；3.3 0.05–1.0g等间隔调幅，单X向输入；二维模型不是双向规范验收的证明，正文标准编号有误须按正式标准引用。
4. Wang et al. (2026), Research on the dynamic response and disaster-resistance performance enhancement of hybrid tower under strong wind and earthquake, Resilient Cities and Structures 5(2):47–64, https://doi.org/10.1016/j.rcns.2026.03.002 。全文3.5、表3、图6/7：160m级钢混塔，II类场地，PEER三条记录，三个地震水准按0.07/0.20/0.40g统一调幅，dt=.02s，前18s截取与基线校正。支持同记录不同水准对照，不照搬短截取或把未明示方向/匹配规则补写为其方法。
5. Yin et al. (2026),《基于精细化有限元模型的风电机组导管架支撑结构地震响应研究》，建筑钢结构进展28(9):23–30，https://doi.org/10.13969/j.jzgjgjz.20250109003 ，https://cjournal.hep.com.cn/1671-9379/CN/10.13969/j.jzgjgjz.20250109003 。3.1/3.2：13.6MW海上机组，II类第二组、5%谱阻尼，3条PEER实测记录，明确理论研究未加人工波；同波调幅三烈度罕遇、单向X输入。可借鉴研究设计，不把海上导管架要求直接等同陆上混塔。
6. Khalil, Stafford & Elghazouli (2025), Risk-Based Structural Seismic Response Assessment of Large-Scale Jacket-Supported Offshore Wind Turbines, Earthquake Engineering & Structural Dynamics 54:2044–2061, https://doi.org/10.1002/eqe.4348 。4.1.2：每强度水准30条三分量记录，水平RotD50与竖向谱匹配，研究限定最大倍率3，检查显著持时；采用与其地震动预测模型相一致的统计目标谱，不是GB/T50011规范谱定义的直接证明。
7. Boore (2010), Orientation-independent, nongeometric-mean measures of seismic intensity from two horizontal components of motion, BSSA100(4):1830–1835, https://doi.org/10.1785/0120090400 ，USGS https://pubs.usgs.gov/publication/70041869 。RotD50方法定义与统计解释，独立于原记录仪器方向。

## 三、项目决定建议与现有证据
目前 51583382256 已完成21条真实双水平时程校验、63输入、126原改候选的screen/fine版本核验；未运行Abaqus Data Check。九类RotD50十点均谱偏差均≤20%，独立X/Z同目标检查4/9通过。后者是研究诊断，不再当作已获规范证实的强制淘汰门槛；三套罕遇X方向近40%差异如实保留，不能从RotD50中隐藏。不得任意单独放缩两个分量以凑谱。固定代表性场地、共同倍率、真实双水平记录、现有高塔主要模态周期及文献1/T长周期延拓，明确其研究假设。RotD50匹配的是研究用代表谱，尚未证明与正式场地/规范方向谱严格等价。
建议保留现有21波作为论文参数研究矩阵，先开展必要的同模型反应谱基准与原生Data Check，再以真实响应及方向差异判断是否补充少量控制算例；不用工程场址认证阻断可限定的学术研究，但不擅自解除现有HOLD，不宣称规范验收、不自动替换63波。若严格执行GB50191工程要求，另核人工波、竖向作用、场址、阻尼及适用规范原条文；这些与当前论文参数研究分开。纯风照常进行。无新增数值求解。
