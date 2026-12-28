# 12月讨论后论文进展汇报

梁宇　2026年12月28日

第 1 至 30 页为主讲，第 31 至 52 页供讨论时查阅。

## 第 1 页　研究进展汇报

两位老师好，我是梁宇。我把上次讨论的意见逐条写了回复。今天想重点汇报钢塔和混凝土塔交界处的受力。

我把筋束初应力提高了 1%。截面平均压应力确实增大了，但靠近承托面的外侧拉应力也增大了。下面我把预压和风震作用分开说明。

对应讨论时段　12:52–15:25、50:28–52:24

资料　[阶段回复](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/cloud-completion-20261223/paper/v18/meeting-20261227/REPLY.md)　[原塔过渡区结果核查](https://github.com/g2066203208-beep/voxel-frontier/blob/d6fbca68b1f481e8497afcf4b6c36367a449b82d/research/wind-tower/cloud-completion-20261223/paper/v18/stage2-local-E-results-20261228/balanceA100/README.md)

## 第 2 页　上次讨论意见与论文各章的修改进展

我把两位老师的意见分为模型、荷载、整体响应和结合部四方面。第四章解释沿高度的响应差异，第五章核对结合部的传力和局部薄弱位置。

书面材料逐项列出原话时间、已完成的工作、目前困难和拟交日期。

对应讨论时段　12:52–15:25、28:03–33:20、50:28–52:24

资料　[逐项复核](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8137858371)　[六章分节回复](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8138373089)　[原塔过渡区结果核查](https://github.com/g2066203208-beep/voxel-frontier/blob/d6fbca68b1f481e8497afcf4b6c36367a449b82d/research/wind-tower/cloud-completion-20261223/paper/v18/stage2-local-E-results-20261228/balanceA100/README.md)

## 第 3 页　158 m 混合塔筒在 112 m 高程处连接钢塔与混凝土塔

左图是10 MW参考机组，塔底固定。塔顶环高158 m，机组参考点高160 m。机舱和风轮简化为梁和质量单元，结构计算采用机组六分量荷载及塔身分布风荷载。

中图上部钢塔底节记作 S01，下部混凝土顶节记作 C31。法兰按半径2.35 m分内外区。预压和自重平衡后，36束预应力筋的合力为48.901 MN。

对应讨论时段　15:27–16:42、33:20–40:35

资料　[输入核查](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/cloud-completion-20261223/paper/v18/MODEL_EVIDENCE.md)　[原生网格图](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/cloud-completion-20261223/paper/v18/native/README.md)

## 第 4 页　文献原型的一阶频率与现用整机的前四阶振型

文献给出的是模拟值，只用一阶频率核对原型复现模型。0.8%对应这两项数值，现用整机模型需单独说明。

A100的前两阶频率很接近。地震输入在约6.7秒附近的谱值，会影响一阶响应的解释。图中颜色反映归一化振型幅值。

对应讨论时段　16:42–18:53

资料　[频率与模态分量](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/seismic-audit-20261224/native-prep-21-v3/serial-20261226/advisory_audit_20261227/mode30.csv)　[文献表号与复现结果](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/cloud-completion-20261223/paper/advisor-report-20261226/04-completed-work-and-findings-20261227.md)

## 第 5 页　原塔单风、单震与组合工况的计算范围

28项强风来自原塔48项动力风输入中的高风速部分。25 m/s有6对湍流，40和50 m/s分别有2对和6对偏航。另有五档正常湍流用于风速对照。

九组单震中的原生对照为七度设防D05、D07和八度罕遇R01至R07。逐数组用最大绝对差除以该数组最大绝对值，最大相对差小于0.021%。这部分线性重建复用了既有解。

组合条件数包括多次转角和时移。核对了额定风与D05的原生组合、17个单风张量结果及651个既有组合参考点峰值。

对应讨论时段　18:56–23:32、23:32–28:03

资料　[原生进度及证据](https://github.com/g2066203208-beep/voxel-frontier/issues/52)　[分项选样复核](https://github.com/g2066203208-beep/voxel-frontier/blob/74d801d2c94456529a52d858a5b08c11ee6efc04/research/wind-tower/cloud-completion-20261223/paper/v18/phase1-close-20261228/load-screening-controls/README.md)　[地震方向和组合统计](https://github.com/g2066203208-beep/voxel-frontier/blob/e107fabab068f9b15c186abcceb0e987de2ae275/research/wind-tower/cloud-completion-20261223/paper/v18/phase1-effects/hazard_metrics/HAZARD_METRICS.md)　[长周期谱复核](https://github.com/g2066203208-beep/voxel-frontier/blob/e107fabab068f9b15c186abcceb0e987de2ae275/research/wind-tower/cloud-completion-20261223/paper/v18/phase1-effects/code_basis/README.md)　[运行风原始输出复核](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/cloud-completion-20261223/paper/v18/INFLOW36.md)　[五档风速对照](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8140434330)　[九组单震结果](https://github.com/g2066203208-beep/voxel-frontier/blob/cb2ea8728563de079ba5655591d02ee814cee6fc/research/wind-tower/cloud-completion-20261223/paper/v18/phase1-close-20261228/NEW21-nine-reconstructed/nine.csv)　[数值复核](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8143864921)　[组合计算说明](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8141229321)　[原塔过渡区结果核查](https://github.com/g2066203208-beep/voxel-frontier/blob/d6fbca68b1f481e8497afcf4b6c36367a449b82d/research/wind-tower/cloud-completion-20261223/paper/v18/stage2-local-E-results-20261228/balanceA100/README.md)

## 第 6 页　十年一遇风速在 20 年内至少被超过一次的概率约为 88%

按上次讨论的20年举例，5年一遇的年超越概率是20%，20年内至少一次超过该风速的概率为98.85%。10年一遇的对应结果为87.84%。

我用参考区域21个年最大值拟合返回水平。100 m高度的逐时资料与轮毂处10分钟风样不同。两种拟合的差别也说明，尾部估计受资料长度影响。

地震发生时的风况需单独说明。这里的概率没有乘到风荷载或地面加速度上。

对应讨论时段　23:32–26:23

资料　[统计定义及检查](https://github.com/g2066203208-beep/voxel-frontier/blob/e107fabab068f9b15c186abcceb0e987de2ae275/research/wind-tower/cloud-completion-20261223/paper/v18/phase1-effects/code_basis/README.md)　[论文分节与资料来源](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8138373089)

## 第 7 页　风与地震作用的弯矩增量随时间变化

在93.50秒，单风、单震和组合的交界弯矩增量模分别为58.314、33.334和78.493 MN·m。顺着两个方向分量合成后再求模。上次老师问到组合权重。设计分项系数使用相应条文的取值，实际时程输入保留风和地震各自的方向、正负号和到达时刻。

单风、单震和组合三步从同一平衡状态出发。两个单项的最大值可能发生在不同时间和位置，直接相加会丢掉这些信息。

现阶段用停驻极端风与罕遇地震比较结构响应。风震共同发生频率和完整停机响应仍缺资料。

对应讨论时段　23:32–28:03、36:50–38:00

资料　[IEC 61400-1:2019 标准信息](https://webstore.iec.ch/en/publication/26423)　[条文核验及适用边界](https://github.com/g2066203208-beep/voxel-frontier/blob/e107fabab068f9b15c186abcceb0e987de2ae275/research/wind-tower/cloud-completion-20261223/paper/v18/phase1-effects/code_basis/README.md)　[NB/T 11600—2024 适用范围](https://std.samr.gov.cn/hb/search/stdHBDetailed?id=27F4946613AA0758E06397BE0A0A01BA)　[D05 三步原生计算](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/seismic-audit-20261224/native-prep-21-v3/serial-20261226/operating_20261226/README.md)　[三步时程及峰值](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/seismic-audit-20261224/native-prep-21-v3/serial-20261226/operating_20261226/README.md)　[截面传力对照](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/cloud-completion-20261223/paper/v18/AXIAL_TRANSFER.md)

## 第 8 页　五档正常湍流中，11.4 m/s 下四个部位的采样峰值均最大

五档风均为正常湍流，采用同一个随机种子20261124。钢塔底节对应的风速灵敏度最大，法兰内区虽然应力水平高，对风速的相对变化却最小。

相邻区间的灵敏度为 ln(σ₂/σ₁) 除以 ln(U₂/U₁)。把分段绝对值按对数风速间隔加权，可避免上升段和下降段相互抵消。

结论限于同一风场种子和共同取样时段。不能由五档离散结果确定所有风场下的最大值。

对应讨论时段　18:56–23:32

资料　[五档风速对照](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8140434330)

## 第 9 页　50 m/s 停驻风下，偏航改变使机组加速度降低、结合部弯矩增大

保持风场和风速不变，把偏航角从负8度改成正8度，逐对求峰值比。六对样本的加速度几何平均变化率为负25.40%，法兰弯矩增量为正32.06%。

最后一列每次去掉一个风场，用剩下五对重算。六次结果的变化方向都没有改变。最低轴向应力采用时程最小值，其余指标取峰值。

对应讨论时段　18:56–23:32、40:35–44:09

资料　[六对风场的响应比](https://github.com/g2066203208-beep/voxel-frontier/blob/e107fabab068f9b15c186abcceb0e987de2ae275/research/wind-tower/cloud-completion-20261223/paper/v18/phase1-effects/wind_metrics/WIND_SECTION.md)　[逐对剔除](https://github.com/g2066203208-beep/voxel-frontier/blob/e107fabab068f9b15c186abcceb0e987de2ae275/research/wind-tower/cloud-completion-20261223/paper/v18/phase1-effects/wind_metrics/robustness.csv)　[相关文献及方法边界](https://github.com/g2066203208-beep/voxel-frontier/blob/e107fabab068f9b15c186abcceb0e987de2ae275/research/wind-tower/cloud-completion-20261223/paper/v18/phase1-effects/wind_metrics/SOURCES.md)

## 第 10 页　九组单震计算中，法兰弯矩增量随同一记录的调幅增大

每个水准选7对记录，共21对，来自14个地震事件。每对在三档烈度内只调整幅值。三档的线性弯矩增量按幅值成比例变化。

七度罕遇条件下，R01与R05的法兰弯矩增量峰值分别为9.65和188.21 MN·m，约相差19.5倍。同为七度，仍需说明采用哪一条记录。

R04的筋束总拉力最高约48.919 MN，初值为48.901 MN。下阶段按指标保留记录。九组谱比较见第34页。

对应讨论时段　18:56–23:32

资料　[九组单震结果](https://github.com/g2066203208-beep/voxel-frontier/blob/cb2ea8728563de079ba5655591d02ee814cee6fc/research/wind-tower/cloud-completion-20261223/paper/v18/phase1-close-20261228/NEW21-nine-reconstructed/nine.csv)　[数值复核](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8143864921)　[单震弯矩的两因素比较](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8144016749)　[两种谱比较](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8142970537)

## 第 11 页　D05 起震后第 57 秒，混凝土顶节最大主应力比单风高约 27%

同一个地震时刻下，混凝土顶节的最大主应力由18.937增至24.033 MPa。三张图各取截段内最大值，位置不必相同。

组合应力按同一点的张量分量相加后再求主应力。不能直接把左右两项最大值相加。

对应讨论时段　12:52–15:25、23:32–28:03

资料　[逐帧响应](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/seismic-audit-20261224/native-prep-21-v3/serial-20261226/operating_20261226/native_frames.csv)　[三步作业](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/seismic-audit-20261224/native-prep-21-v3/serial-20261226/operating_20261226/README.md)

## 第 12 页　D05 组合工况中，最大水平位移在塔顶，最大加速度在 123.5 m

把整塔分成72个上下缘节点环，按环统计位移和加速度。右图的143个截面弯矩来自应力积分，虚线标出112 m的材料交界。

图上每个高度各自取峰。左图和中图最大值的高程相差34.5 m，所以塔顶位移不能代替沿高加速度检查。

对应讨论时段　12:52–15:25、32:50–33:20、46:11–50:20

资料　[整塔数据和交叉复核](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8138373089)　[既有三步结果](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/seismic-audit-20261224/native-prep-21-v3/serial-20261226/operating_20261226/README.md)

## 第 13 页　D05 组合工况中，结合部弯矩比塔顶位移早 34.25 s 达峰

两图取自同一条组合时程。钢塔底节在59.25秒的等效应力为131.305 MPa，在93.50秒为119.305 MPa。

对应的法兰弯矩增量分别为87.594和78.493 MN·m。混凝土顶节最大主应力也从26.157降到24.278 MPa。第38和39页给出法兰和混凝土的同帧结果。

对应讨论时段　12:52–15:25、40:35–44:09

资料　[同帧图和极值定位](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/cloud-completion-20261223/paper/v18/native/README.md)　[截面传力对照](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/cloud-completion-20261223/paper/v18/AXIAL_TRANSFER.md)　[三类作用结果](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/seismic-audit-20261224/native-prep-21-v3/serial-20261226/operating_20261226/README.md)

## 第 14 页　换用七度设防记录 D07 后，两项峰值同时出现在 95.75 s

与上一例保持相同风场和起震时刻，只换地震记录。在0.25秒的场输出间隔下，D07的塔顶位移和交界弯矩在同一帧达到最大。

这两条记录说明错峰时间随地震输入变化。后续提取时，先分别找各指标的峰值，再调出相应时刻两侧塔段的应力场。

对应讨论时段　23:32–28:03、40:35–44:09

资料　[D07 同步检验](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8119590457)　[窗口敏感性](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8121701312)

## 第 15 页　50 m/s 停驻风下，偏航角对法兰应力的影响比对两侧塔段更大

两组停驻风的偏航角不同，不能用左图的差异估算纯风速效应。每个工况等权，用Shapley方法把共同影响分给相关因素。单风分运行、40 m/s停驻和50 m/s停驻三组，分别计算各部位峰值的方差贡献。

运行组只用一个种子，两档风速9.344和19.202 m/s，两种湍流和两个塔身风切变指数。统计30至270秒时，法兰外区的湍流类型份额为98.88%。改取30至135秒后为65.85%，因此结论限于所取时段。

40 m/s比较两组风场下的正负20度，50 m/s比较六组风场下的正负8度。罕遇单震按七对记录、三档烈度和四个转角计算。这里的角度含正反向。

对应讨论时段　18:56–23:32

资料　[应力方差分解](https://github.com/g2066203208-beep/voxel-frontier/blob/cb2ea8728563de079ba5655591d02ee814cee6fc/research/wind-tower/cloud-completion-20261223/paper/v18/phase1-close-20261228/matched-earthquake-wind/effects.csv)　[组合计算说明](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8141229321)　[Owen, 2014. Sobol Indices and Shapley Value. SIAM/ASA Journal on Uncertainty Quantification, 2, 245–251.](https://doi.org/10.1137/130936233)

## 第 16 页　运行风与设防地震组合时，地震记录和强度合计贡献超过 93%

8组运行风分别与7对设防地震记录、3档烈度、4个转角和3个起震时刻交叉，共2016个条件。输入转角取0、90、180、270度，起震时刻为风加载后30、40、50秒。

各部位都按同一监测范围和0.05秒间隔取应力峰值。把各因素自身的方差和分摊的交互方差相加，再除以该指标的总方差。

记录之间的差异包含频谱、持时和分量。法兰内区的方向份额高于湍流类型，其他部位则不同。这个排序不能用来推算场址年风险，也不能替代五档单风对照。

对应讨论时段　23:32–28:03

资料　[应力方差分解](https://github.com/g2066203208-beep/voxel-frontier/blob/cb2ea8728563de079ba5655591d02ee814cee6fc/research/wind-tower/cloud-completion-20261223/paper/v18/phase1-close-20261228/matched-earthquake-wind/effects.csv)　[组合计算说明](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8141229321)　[Owen, 2014. Sobol Indices and Shapley Value. SIAM/ASA Journal on Uncertainty Quantification, 2, 245–251.](https://doi.org/10.1137/130936233)

## 第 17 页　八度设防地震下，D07 的外区应力较大，D04 的放大率较高

三组均来自运行组合。先在0.05秒间隔的结果中选出候选，再按0.005秒复核。图中各部位独立取峰。D07和D04依次采用极端和正常湍流，切变指数分别为0.118和0.297，输入转角270度和180度，起震时刻50秒和30秒。

七度D07的四个峰值出现在起震后53.995至54.010秒。八度D04的外区峰值要到起震后125.495秒才出现。

钢塔底节、法兰内外区和混凝土顶节分别监测48、40、24和7个积分点。局部峰值还需用完整应力场核对。线性应力超限不能据此判定开裂或塑性破坏。

对应讨论时段　12:52–15:25、42:45–44:09

资料　[候选组合复核](https://github.com/g2066203208-beep/voxel-frontier/blob/cb2ea8728563de079ba5655591d02ee814cee6fc/research/wind-tower/cloud-completion-20261223/paper/v18/phase1-close-20261228/matched-earthquake-wind/fine.csv)　[组合计算说明](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8141229321)

## 第 18 页　同一风震工况下，钢混结合部各部位的峰值时刻不同

这一页按三层法兰原塔的全场输出取峰。法兰内区在 60.50 秒达到峰值，钢底和混顶早 1.25 秒。

后续六层法兰计算可在相同输入下比较七个结构状态。不同网格和输出范围下的峰值要分开读。

对应讨论时段　12:52–15:25、28:03–33:20、40:35–45:53

资料　[意见逐条回复](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/cloud-completion-20261223/paper/v18/meeting-20261227/REPLY.md)　[无量纲比较](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/cloud-completion-20261223/paper/v18/DIMENSIONLESS_SENSITIVITY.md)　[三步时程及峰值](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/seismic-audit-20261224/native-prep-21-v3/serial-20261226/operating_20261226/README.md)　[组合计算说明](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8141229321)　[数值复核](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8143864921)　[钢混承托区试算](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8121994969)　[三阶段研究表](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8116886500)　[参数来源](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8119708470)　[原塔过渡区结果核查](https://github.com/g2066203208-beep/voxel-frontier/blob/d6fbca68b1f481e8497afcf4b6c36367a449b82d/research/wind-tower/cloud-completion-20261223/paper/v18/stage2-local-E-results-20261228/balanceA100/README.md)

## 第 19 页　钢混结合部的三项参数试验

四个新增的弹性模量对照均已完成 Abaqus 原生动力求解。原塔和两个筋束初应力对照沿用已有结果，合计七种结构状态。

钢底 S01 与混顶 C31 的弹性模量基准分别为 206 和 36.5 GPa。只改变对应节段的 E，质量、截面、连接和荷载保持一致。1% 是求局部变化率的步长。

全塔取 30 阶模态，步长 0.005 s。内区监测点峰值在 59.40 s，外区在 59.35 s。法兰监测点按 0.05 s 取样。第 18 页使用三层法兰、0.25 s 全场结果，峰值范围不同。

对应讨论时段　12:52–15:27、42:45–45:53

资料　[原塔六层法兰七状态峰值](https://github.com/g2066203208-beep/voxel-frontier/blob/c0bdf61bba80012b862ddc0f97dff6ed5f741c71/research/wind-tower/cloud-completion-20261223/paper/v18/stage2-local-E-results-20261228/summary/peaks.csv)　[第二阶段工况与参数依据](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8146479416)　[四个新增动力作业的原生记录](https://github.com/g2066203208-beep/voxel-frontier/blob/c0bdf61bba80012b862ddc0f97dff6ed5f741c71/research/wind-tower/cloud-completion-20261223/paper/v18/stage2-local-E-results-20261228/native_results.csv)

## 第 20 页　钢塔底节与混凝土顶节的应力灵敏度

灵敏度 S 等于上调后的响应减去下调后的响应，再除以 0.02 倍基准响应。0.3805 表示筋束初应力增加 1% 时，混顶主拉应力在基准附近约增加 0.38%。

钢底自身弹性模量的系数为 0.1651。钢底 E 上调 1% 时，钢底等效应力升高 0.2055 MPa，塔顶水平位移减少约 1.31 mm。

各响应分别比较。这里的局部导数和第一阶段的荷载方差贡献率含义不同。若改动壁厚，还须考虑新增质量及截面惯性矩变化。

对应讨论时段　12:52–15:27、42:45–45:53

资料　[七状态中心差分](https://github.com/g2066203208-beep/voxel-frontier/blob/c0bdf61bba80012b862ddc0f97dff6ed5f741c71/research/wind-tower/cloud-completion-20261223/paper/v18/stage2-local-E-results-20261228/summary/selected.csv)　[原塔六层法兰七状态峰值](https://github.com/g2066203208-beep/voxel-frontier/blob/c0bdf61bba80012b862ddc0f97dff6ed5f741c71/research/wind-tower/cloud-completion-20261223/paper/v18/stage2-local-E-results-20261228/summary/peaks.csv)　[参数取值及方法](https://github.com/g2066203208-beep/voxel-frontier/blob/c0bdf61bba80012b862ddc0f97dff6ed5f741c71/research/wind-tower/cloud-completion-20261223/paper/v18/stage2-local-E-results-20261228/METHOD.md)

## 第 21 页　预压平衡后，混凝土顶节在承托面下方出现内压外拉

对比同一截面不同时刻，可见预压已形成内外层应力反号。风震弯曲使外层沿周向出现拉压分区。受拉范围缩小与峰值升高可以同时出现。

内外层按实体单元积分点半径划分。此处为承托面以下 0.35 m 的实体应力。109.20 m 的混凝土水平缝另列。

预压末、重力末与组合响应均取总轴向应力。混凝土采用弹性本构，图中受拉点数不能换算为裂缝数。

对应讨论时段　12:52–15:27、42:45–45:53

资料　[原塔分层应力](https://github.com/g2066203208-beep/voxel-frontier/blob/c0bdf61bba80012b862ddc0f97dff6ed5f741c71/research/wind-tower/cloud-completion-20261223/paper/v18/stage2-local-E-results-20261228/C31_rings.csv)　[周向坐标和逐点应力](https://github.com/g2066203208-beep/voxel-frontier/blob/c0bdf61bba80012b862ddc0f97dff6ed5f741c71/research/wind-tower/cloud-completion-20261223/paper/v18/stage2-local-E-results-20261228/C31_azimuth.csv)

## 第 22 页　预应力提高后，外层拉应力在风震加载前已经增大

组合总轴向应力等于重力平衡末态加动力增量。预压末三档为 9.46876、9.56927 和 9.66972 MPa，说明预压阶段已经形成差别。

截面拟合保留合力与两个方向的弯矩。初应力上调后，各项变化依次为 −0.07069255、+0.00000014、+0.17113791 MPa，轴向合计增加 0.10044550 MPa。表格数值独立四舍五入。

最大主应力的变化为 0.10031 MPa，和这里的轴向应力分量略有差别。局部分量含网格和边界条件的影响，需进一步核查。

对应讨论时段　12:52–15:27、42:45–45:53

资料　[同一控制点分量](https://github.com/g2066203208-beep/voxel-frontier/blob/c0bdf61bba80012b862ddc0f97dff6ed5f741c71/research/wind-tower/cloud-completion-20261223/paper/v18/stage2-local-E-results-20261228/C31_axis.csv)　[逐项差分](https://github.com/g2066203208-beep/voxel-frontier/blob/d6fbca68b1f481e8497afcf4b6c36367a449b82d/research/wind-tower/cloud-completion-20261223/paper/v18/stage2-local-E-results-20261228/balanceA100/differences.csv)　[离散面积与拟合计算](https://github.com/g2066203208-beep/voxel-frontier/blob/d6fbca68b1f481e8497afcf4b6c36367a449b82d/research/wind-tower/cloud-completion-20261223/paper/v18/stage2-local-E-results-20261228/balanceA100/compare.py)

## 第 23 页　结合部弯矩达峰时，混凝土测点的轴向应力增量主要来自风

右表先说明预压作用下截面合力接近平衡时，外层仍可受拉。左图比较两个关键时刻该点的应力增量。

59.25 秒时单风和单震增量分别为 20.37436 和 0.01460 MPa，组合总值为 26.13359 MPa。93.50 秒时组合轴向应力降至 22.79526 MPa。该分量不能代表整个结构。

三个动力步各核对了共同时间段内的 421 帧。线性增量的叠加误差很小。法兰截面预压轴力估算的最大余差约为筋束合力的 1.82%，不能反推局部接触压力。

对应讨论时段　12:52–15:27、23:32–28:03

资料　[原塔三类荷载对照](https://github.com/g2066203208-beep/voxel-frontier/blob/d6fbca68b1f481e8497afcf4b6c36367a449b82d/research/wind-tower/cloud-completion-20261223/paper/v18/stage2-local-E-results-20261228/balanceA100/A100_layers.csv)　[八个截面内力](https://github.com/g2066203208-beep/voxel-frontier/blob/d6fbca68b1f481e8497afcf4b6c36367a449b82d/research/wind-tower/cloud-completion-20261223/paper/v18/stage2-local-E-results-20261228/balanceA100/A100_sections.csv)　[逐帧及应变复核](https://github.com/g2066203208-beep/voxel-frontier/blob/d6fbca68b1f481e8497afcf4b6c36367a449b82d/research/wind-tower/cloud-completion-20261223/paper/v18/stage2-local-E-results-20261228/balanceA100/detail.zip)

## 第 24 页　预压后，混凝土顶节外半壁平均受拉，局部峰值尚未收敛

基准取自 11.4 m/s 正常湍流风与七度设防候选 D05 组合算例的 A100 原塔。仅比较预压平衡末，此时尚未加载重力、风和地震。法兰厚 100 mm，沿厚度分 6 层。

固定 C31 周向 48 等分和同一体积，先在单元内等权平均积分点 S22，再按单元体积加权。R8 外半壁有 576 个积分点受拉，共 768 个。平均受拉不代表全壁受拉。位移偏差按五个标高中间节点环平均轴向位移相对内外缘插值的偏差计算。

四组新增预压均完成。I2 首次在装配时异常退出，相同输入在独立目录完成。R8 在 109.20 m 处多一条关于相邻混凝土段绑定面网格疏密的警告，未改变绑定关系。I4 和 R8 的平均值都约为 4.74 MPa，局部峰值仍相差约 3.55 MPa。

与第 19 页的组合最大主应力区别开。预压应力可以说明受力特点，不能据此判定裂缝或接缝张开。

对应讨论时段　12:52–15:25、42:45–44:09

资料　[五组对照及限制](https://github.com/g2066203208-beep/voxel-frontier/blob/edcc7c600ff00a2fcb4daebdb9d3f9bef21fa2c9/research/wind-tower/cloud-completion-20261223/paper/v18/stage2-local-E-results-20261228/balanceA100/mesh-preload/README.md)　[同体积应力比较](https://github.com/g2066203208-beep/voxel-frontier/blob/edcc7c600ff00a2fcb4daebdb9d3f9bef21fa2c9/research/wind-tower/cloud-completion-20261223/paper/v18/stage2-local-E-results-20261228/balanceA100/mesh-preload/refined_summary.csv)　[预压作业回执](https://github.com/g2066203208-beep/voxel-frontier/blob/edcc7c600ff00a2fcb4daebdb9d3f9bef21fa2c9/research/wind-tower/cloud-completion-20261223/paper/v18/stage2-local-E-results-20261228/balanceA100/mesh-preload/receipt.csv)　[原生记录](https://github.com/g2066203208-beep/voxel-frontier/blob/edcc7c600ff00a2fcb4daebdb9d3f9bef21fa2c9/research/wind-tower/cloud-completion-20261223/paper/v18/stage2-local-E-results-20261228/balanceA100/mesh-preload/native.zip)　[绑定约束说明](https://docs.software.vt.edu/abaqusv2025/English/SIMACAECSTRefMap/simacst-c-tiedconstraint.htm)

## 第 25 页　70 m/s 满载时，混凝土水平接缝有 91 个节点满足分离判据

这两组静力计算只改变C30与C31之间的混凝土节段接缝，采用可分离硬接触，摩擦系数0.5。两档稳态极端风均取力控制方向，不能据此确定普遍的开缝临界风速。

钢混承托面位于上方2.8 m。该面的试算在预压时就有异常开距，56 m/s出现过大的局部变形，70 m/s未取得满载解。两项均不作为实际开裂证据。

对应讨论时段　12:52–15:25、42:45–45:53

资料　[水平接缝试算](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8121575375)　[钢混承托区试算](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8121994969)

## 第 26 页　已有改型对照中，法兰全板峰值下降，外区峰值均上升

老方案同时改变了几何和材料参数。10对原生动力结果按相同输入逐对比较，每一个部位都在自己的时程内取峰。

全板与外区的趋势相反，外区增加5.34%至9.19%。下一步要查清钢塔向法兰传力时，外区局部弯曲是否加剧。

早期单震只有一对，采用GeoNet NNZ记录，与这次重新选择的七对罕遇记录分开。

对应讨论时段　40:35–45:53

资料　[逐案结果](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/cloud-completion-20261223/paper/v18/structure_tradeoffs.csv)　[三类工况的中位数](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/cloud-completion-20261223/paper/v18/structure_by_load.csv)

## 第 27 页　70 m/s 稳态风下，IR120 两侧塔段的应力降幅均小于 2%

在同一稳态工况下，钢侧应力下降0.42%，混凝土侧下降1.89%，法兰外区反而升高约3.72%。图中每列的色标一致。

对应讨论时段　12:52–15:25、40:35–45:53

资料　[两构造的稳态风原生归档](https://drive.google.com/drive/folders/1f30K_MdxBpdqn1pnLRWejynF6ftF8nvW)

## 第 28 页　近期工作安排与塔底荷载交接

我负责把塔底反力换算到与基础模型一致的参考点，拟与金宇辉逐项核对。会后把意见、回应、困难和日期整理进同一份材料。

目前的计算困难是顶节预压位移沿高交替变化。五组对照中外半壁平均受拉，局部峰值对网格仍很敏感。各日期是拟交时间，尚待讨论。

对应讨论时段　46:11–52:24 和 12 月 26 日补充意见

资料　[逐项回复与时间表](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/cloud-completion-20261223/paper/v18/meeting-20261227/REPLY.md)　[原塔过渡区结果核查](https://github.com/g2066203208-beep/voxel-frontier/blob/d6fbca68b1f481e8497afcf4b6c36367a449b82d/research/wind-tower/cloud-completion-20261223/paper/v18/stage2-local-E-results-20261228/balanceA100/README.md)

## 第 29 页　下次拟与两位老师讨论的三个问题

我想请两位老师讨论正文工况、结合部评价指标和局部验证的范围。

我会联系吉老师确认讨论时间。拟定日期和分工尚待确认。

对应讨论时段　50:28–52:24及12月26日补充

资料　[12月会后工作安排](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8138373089)　[原塔过渡区结果核查](https://github.com/g2066203208-beep/voxel-frontier/blob/d6fbca68b1f481e8497afcf4b6c36367a449b82d/research/wind-tower/cloud-completion-20261223/paper/v18/stage2-local-E-results-20261228/balanceA100/README.md)

## 第 30 页　致谢

谢谢两位老师。后面附了工况、方向、网格和接缝的详细对照，讨论时可直接查阅。

## 第 31 页　补充资料　计算模型的荷载传递与边界条件

该模型用于参考塔的工况对照。结合部以上是4节钢筒，下方是31节混凝土筒。普通钢筋未显式建模，混凝土采用弹性本构。

36束预应力筋给定初应力后的名义合力为51.6096 MN，重力平衡后为48.901 MN。两者之差来自模型的平衡过程，不能当作长期预应力损失。

对应讨论时段　15:27–16:42、33:20–38:00、38:48–40:34

资料　[计算模型及输入核查](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/cloud-completion-20261223/paper/v18/MODEL_EVIDENCE.md)　[数据来源与逐节说明](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8138373089)

## 第 32 页　40 m/s 停驻风下，两组正偏航的交界应力峰值均较高

保持停驻风速40 m/s和同一风场，将偏航角由负20度改为正20度。左图为各指标峰值的配对变化。第二风场正偏航的交界应力采用经核对的模态恢复值。

右图比较不同采样间隔。机组加速度变化对采样间隔敏感，不能用稀疏场输出代替高频参考点结果。

对应讨论时段　21:31–23:32、40:35–44:09

资料　[40 m/s 配对与输出间隔](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8123271610)

## 第 33 页　25 m/s 下，正常湍流和极端湍流的响应差异

以25 m/s第6号风样为例，只在塔顶位移最大时读法兰弯矩，极端湍流相对正常湍流下降10.07%。分别对弯矩取峰后，结果改为上升5.66%。

最后一列是六对样本的几何平均变化率。每一对都保持随机种子相同。

对应讨论时段　18:56–23:32、40:35–44:09

资料　[输入与响应对照方法](https://github.com/g2066203208-beep/voxel-frontier/blob/e107fabab068f9b15c186abcceb0e987de2ae275/research/wind-tower/cloud-completion-20261223/paper/v18/phase1-effects/wind_metrics/WIND_SECTION.md)　[第 6 号极端湍流计算与核验](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8124803444)　[配对进展](https://github.com/g2066203208-beep/voxel-frontier/issues/52)

## 第 34 页　九组旋转中位谱均在比较线内，固定双轴有四组同时满足

左侧先对各旋转方向取中位谱，再按每组七对记录取均值。右侧对两个固定方向分别求平均谱，取两者中的较大偏差。

固定双轴同时落在比较线内的是六、七、八度多遇和七度设防。其余五组的方向差异要在解释结果时保留，不能仅凭此项决定重新选波。

正负20%是项目采用的比较线。机位长周期目标、设计分组及适用条款需另行核实。

对应讨论时段　18:56–23:32、36:50–40:34

资料　[两种谱比较](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8142970537)　[九组单震结果](https://github.com/g2066203208-beep/voxel-frontier/blob/cb2ea8728563de079ba5655591d02ee814cee6fc/research/wind-tower/cloud-completion-20261223/paper/v18/phase1-close-20261228/NEW21-nine-reconstructed/nine.csv)

## 第 35 页　八度罕遇地震下，仅取原方向时机组加速度的低估率中位数为 16.29%

调幅斜率和方向低估率回答两个不同问题。前者保持记录不变，后者将八度罕遇的双水平输入每隔15度旋转一次。

先对每条记录找到24个方向中最大响应，再用其与原方向的差除以该最大响应。表中的中位数取自七条记录。含初始应力的总应力与输入幅值通常不成正比。

对应讨论时段　18:56–23:32、28:03–33:20

资料　[地震输入及方向比较](https://github.com/g2066203208-beep/voxel-frontier/blob/e107fabab068f9b15c186abcceb0e987de2ae275/research/wind-tower/cloud-completion-20261223/paper/v18/phase1-effects/hazard_metrics/HAZARD_METRICS.md)　[分记录方向结果](https://github.com/g2066203208-beep/voxel-frontier/blob/e107fabab068f9b15c186abcceb0e987de2ae275/research/wind-tower/cloud-completion-20261223/paper/v18/phase1-effects/hazard_metrics/audit1/angles_by_record.csv)　[调幅结果](https://github.com/g2066203208-beep/voxel-frontier/blob/e107fabab068f9b15c186abcceb0e987de2ae275/research/wind-tower/cloud-completion-20261223/paper/v18/phase1-effects/hazard_metrics/audit1/elasticity_summary.csv)

## 第 36 页　长时强风和已有原生地震算例的控制工况

表内峰值均按0.25秒的共同场输出与末帧读取。加密取样后，R05的158 m环位移从8.223 m变为8.239 m。控制记录不变。

在25 m/s极端湍流风中，第4号风场控制塔顶位移，第5号风场控制法兰弯矩增量。后续局部分析需要分别保留两种情况。

对应讨论时段　12:52–15:25、18:56–23:32、42:45–44:09

资料　[分项峰值、位置和时间](https://github.com/g2066203208-beep/voxel-frontier/blob/74d801d2c94456529a52d858a5b08c11ee6efc04/research/wind-tower/cloud-completion-20261223/paper/v18/phase1-close-20261228/load-screening-controls/README.md)　[双轴研究谱边界](https://github.com/g2066203208-beep/voxel-frontier/blob/e107fabab068f9b15c186abcceb0e987de2ae275/research/wind-tower/cloud-completion-20261223/paper/v18/phase1-effects/code_basis/README.md)　[九组单震结果](https://github.com/g2066203208-beep/voxel-frontier/blob/cb2ea8728563de079ba5655591d02ee814cee6fc/research/wind-tower/cloud-completion-20261223/paper/v18/phase1-close-20261228/NEW21-nine-reconstructed/nine.csv)

## 第 37 页　11.4 m/s 运行风与七度设防地震 D05 的三类响应对照

三组数据来自A100同一个平衡状态下的三个独立模态动力步。比较风加载30秒后的104.995秒，单震从记录起点计时。

钢塔底节的峰值差异很小，但这并不说明各时刻的差异都小。第11页单独比较起震后第57秒混凝土顶节的应力。

对应讨论时段　23:32–28:03、36:50–38:00

资料　[三步时程及峰值](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/seismic-audit-20261224/native-prep-21-v3/serial-20261226/operating_20261226/README.md)　[概率说明](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/cloud-completion-20261223/paper/v18/meeting-20261227/REPLY.md)

## 第 38 页　结合部弯矩与塔顶位移峰值时刻的法兰等效应力

按积分点半径 2.35 m 分区。外区峰值为 154.520 MPa，内区峰值为 354.028 MPa。55,296 个积分点的场数据与 48 个加密时程监测点不混用。

应力采用重力平衡末态与模态扰动的同点六分量之和。图例上下限为显示设置，数值以积分点核查记录为准。

对应讨论时段　12:52–15:25、40:35–44:09

资料　[同帧图和极值定位](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/cloud-completion-20261223/paper/v18/native/README.md)　[截面传力对照](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/cloud-completion-20261223/paper/v18/AXIAL_TRANSFER.md)　[三类作用结果](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/seismic-audit-20261224/native-prep-21-v3/serial-20261226/operating_20261226/README.md)

## 第 39 页　混凝土顶缘受拉区随截面弯矩变化

从 143 个代表截面中取临近交界的三个截面。截面力由应力积分近似得到，三个截面的高度、离散方式和穿筋情况不同，不能将弯矩差简单解释为传力损失。

应力采用重力平衡末态与模态扰动的同点六分量之和。图例上下限为显示设置，数值以积分点核查记录为准。

对应讨论时段　12:52–15:25、40:35–44:09

资料　[同帧图和极值定位](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/cloud-completion-20261223/paper/v18/native/README.md)　[截面传力对照](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/cloud-completion-20261223/paper/v18/AXIAL_TRANSFER.md)　[三类作用结果](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/seismic-audit-20261224/native-prep-21-v3/serial-20261226/operating_20261226/README.md)

## 第 40 页　混凝土顶节周向网格从 48 段加密至 96 段，受拉区仍在顶缘

前三页是原构造基准离散。本页单独比较细化后的两套网格，不能与前面的 26.157 MPa 混作同一模型。

法兰厚度方向从 3 层加密到 6 层后，外区应力峰值上升约 13.10%。随后钢塔周向从 24 段改为 48 段，该峰值下降约 12.50%。这正是需要保留网格敏感性结论的原因。

当前混凝土采用弹性本构，顶缘受拉指向后续核查位置，不能从图中确认已有裂缝。

对应讨论时段　12:52–15:25、40:35–44:09

资料　[网格研究](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/seismic-audit-20261224/native-prep-21-v3/serial-20261226/stage2_identification_20261226/README.md)　[同帧传力](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/cloud-completion-20261223/paper/v18/AXIAL_TRANSFER.md)

## 第 41 页　仅取塔顶位移最大帧，25 条时程中有 17 条漏掉钢塔底节应力峰值

我担心只看塔顶位移最大的那张图会遗漏结合部最不利的受力状态，就把选时与验算分开。先只用位移，按两端节点环的拟合转角之差选帧，再到全时程应力表中检验。

这些时程包括15条停驻风、7条八度罕遇候选单震、11.4 m/s和D05的单风、单震及组合三步。部分时程共享输入，表中的条数不能当成概率。

在约0.25秒的保存间隔内，25条转角差峰值均与交界弯矩增量模峰值同帧。这个结果只涉及峰时，不表示方向和幅值相等。筋束峰值命中从17条减到8条，说明不同对象需要各自保留控制时刻。

对应讨论时段　12:52–15:27、42:45–44:09

资料　[固定比较方法](https://github.com/g2066203208-beep/voxel-frontier/blob/2652983206ab1c8db1f8dfcdb09d92bfc171c986/research/wind-tower/cloud-completion-20261223/paper/v18/selection/DESIGN.md)　[标准库重新核算](https://github.com/g2066203208-beep/voxel-frontier/blob/2652983206ab1c8db1f8dfcdb09d92bfc171c986/research/wind-tower/cloud-completion-20261223/paper/v18/selection/verified.json)　[逐案时刻](https://github.com/g2066203208-beep/voxel-frontier/blob/2652983206ab1c8db1f8dfcdb09d92bfc171c986/research/wind-tower/cloud-completion-20261223/paper/v18/selection/times.csv)

## 第 42 页　50 m/s 停驻风组合中，最大弯矩增量与最大放大率出现在不同工况

本表固定八度罕遇和50 m/s停驻，取两种极性和三个起震时刻。504条时程属于该组选定范围，未另计入总数。

R07组合的放大率最大。R05的单震需求较高，放大率虽然只有12.43%，组合弯矩增量却达到384.740 MN·m。

对应讨论时段　23:32–28:03、40:35–45:53

资料　[同窗重建及分项控制](https://github.com/g2066203208-beep/voxel-frontier/blob/e107fabab068f9b15c186abcceb0e987de2ae275/research/wind-tower/cloud-completion-20261223/paper/v18/phase1-effects/hazard_metrics/HAZARD_METRICS.md)　[配对统计和控制时刻](https://github.com/g2066203208-beep/voxel-frontier/blob/e107fabab068f9b15c186abcceb0e987de2ae275/research/wind-tower/cloud-completion-20261223/paper/v18/phase1-effects/hazard_metrics/aligned/aligned.csv)

## 第 43 页　叠加地震后，偏航角对结合部弯矩的影响可能反转

同一风场和记录内，偏航角从负20度改为正20度。第一、第二风场各42对条件中，有3对和5对的法兰弯矩变化方向与单风结果相反。

第二风场R04反向输入时，0.50秒采样漏掉了负偏航的局部峰值。用0.25秒采样比较后，偏航效应变为负值。

对应讨论时段　21:31–23:32、23:32–28:03、42:45–44:09

资料　[配对数据和分量复核](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8138967812)　[事前记录](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8138656350)

## 第 44 页　增加转角差最大帧后，仍可能低估局部应力

增加一帧本来就可能改善峰值估计。所以我把两种方法都限制为最多两帧，重合只算一次。蓝圈选基础反力矩，橙色菱形选交界两环转角差，横轴越靠左漏估越小。

每个风场成对比较正负偏航的不利结果，六组中两侧指标均有五组改善、一组不变。七条地震中有三条改善、四条不变。

R01尤为重要。交界弯矩的峰值恰好取到了，钢塔底节的应力还差6.575 MPa。不能把取图方法当成验算方法，尤其不能据此宣布加厚或换材已解决问题。

对应讨论时段　12:52–15:27、42:45–44:09

资料　[逐案比较](https://github.com/g2066203208-beep/voxel-frontier/blob/2652983206ab1c8db1f8dfcdb09d92bfc171c986/research/wind-tower/cloud-completion-20261223/paper/v18/selection/score.csv)　[每组统计](https://github.com/g2066203208-beep/voxel-frontier/blob/2652983206ab1c8db1f8dfcdb09d92bfc171c986/research/wind-tower/cloud-completion-20261223/paper/v18/selection/summaries.csv)　[组内配对](https://github.com/g2066203208-beep/voxel-frontier/blob/2652983206ab1c8db1f8dfcdb09d92bfc171c986/research/wind-tower/cloud-completion-20261223/paper/v18/selection/comparisons.csv)

## 第 45 页　70 m/s 稳态风下，IR120 的法兰内区应力降低、外区应力升高

本页只比较70 m/s稳态力控制姿态。内区等效应力峰值从382.33降至358.95 MPa，外区从215.17增至223.17 MPa。

动力工况按各自峰值配对，见第26页。两套构造的差别无法单独归因于加厚。

对应讨论时段　40:35–45:53

资料　[动态配对结果](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/cloud-completion-20261223/paper/v18/structure_tradeoffs.csv)　[稳态风保留归档](https://drive.google.com/drive/folders/1f30K_MdxBpdqn1pnLRWejynF6ftF8nvW)

## 第 46 页　板厚保持 100 mm 时，提高屈服参数使预压塑性应变峰值降低 37.08%

两张图取同一预压步骤末态。按100 mm板厚分别使用315和360 MPa屈服参数。Q420N是这次参数比较的假设。

在11.4 m/s正常湍流与七度设防D05组合下，内区监测应力峰值由354.80变为399.85 MPa。屈服参数提高后，应力比有所降低，但下降幅度有限。

另在六层网格下单独改变张拉初应力，降低或提高1%时，预压塑性应变峰值分别改变约负3.92%和正3.98%。这与材料对照的三层网格分开分析。

对应讨论时段　40:35–44:09

资料　[同厚度材料对照](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/seismic-audit-20261224/native-prep-21-v3/serial-20261226/stage2_material_20261227/material_effect.md)　[预应力独立对照](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/seismic-audit-20261224/native-prep-21-v3/serial-20261226/stage2_identification_20261226/pt_analysis.md)

## 第 47 页　调整法兰过渡厚度后，外区弯曲应力总量降低，风致增量升高

外区受弯需要重点检查。板的弯曲刚度与厚度三次方成正比，我保持内外端厚度，调整过渡带中间一排的厚度，使两段对数刚度梯度接近。

在56和70 m/s各两种荷载方向下，外区总应力的厚向一次项峰值略降，风致增量却上升。采用新厚度前还要分别检查平衡状态和动力增量。

对应讨论时段　40:35–45:53

资料　[过渡带厚度方案](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8120210662)

## 第 48 页　同厚度材料对照中，三类荷载下的内区应力比仍大于 1

图中按同一时刻比较两种模型。另从48个共同测点中选出32个内区点，按完整时程取峰，再除以各模型的屈服输入。

预压等效塑性应变减小后，组合工况的内区等效应力峰值由354.80增至399.85 MPa。名义比值仍大于1，需另行分析动力塑性发展。

对应讨论时段　43:35–45:53

资料　[材料对照的监测点与全板时程](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/seismic-audit-20261224/native-prep-21-v3/serial-20261226/stage2_material_20261227/material_effect.md)

## 第 49 页　混凝土截面的名义轴向应力全为压应力，外排仍有局部受拉

在承托面下方0.35 m处，按轴力与双向弯矩拟合的名义应力全为压应力，实体模型的外排却有35个单元出现局部受拉。

这说明仅用截面平均量会遗漏承托边缘的应力集中。混凝土采用弹性本构，现有结果不能直接给出裂缝宽度。

对应讨论时段　12:52–15:25、40:35–45:53

资料　[承托区应力与接触边界](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8121994969)　[水平接缝辅助试算](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8121575375)

## 第 50 页　上部钢塔、过渡段和下部混凝土塔为什么要一起检查？

Zhang等给出了风荷载下上部钢塔、过渡段及下部混凝土的高应力位置。Wang等把不同塔段与预应力索放在一起分析。我用同一时刻的截面内力核对各部分的受力差异。

Dong等研究的是钢过渡段与预埋锚板的接触。其接触面与本塔的绑定假定不同，摩擦、接触面积和预应力损失仅作为连接机理的参考。

何泽瑜《大型混塔式风力机的建模与可靠度分析》第22、66至67页用于核对原型。本塔目前没有将混凝土改成C75。

对应讨论时段　12:52–15:27、42:45–45:53

资料　[Zhang 等，Buildings 2024，14，1740，第 3.2 节图 7](https://www.mdpi.com/2075-5309/14/6/1740)　[Wang 等，Resilient Cities and Structures 2026，5(2)，47–64，图 8 至 13 及第 6 节](https://doi.org/10.1016/j.rcns.2026.03.002)　[Dong 等，Buildings 2025，15，3786，图 8 至 14、17 至 19](https://www.mdpi.com/2075-5309/15/20/3786)　[何泽瑜论文与本塔参数核对](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8119708470)　[文献图表与本塔输出对应](https://github.com/g2066203208-beep/voxel-frontier/blob/cb2ea8728563de079ba5655591d02ee814cee6fc/research/wind-tower/cloud-completion-20261223/paper/advisor-item-preparation-20261223/02-hybrid-connection-literature-output-plan.md)

## 第 51 页　同一时刻，混凝土侧局部轴向应力增量为名义值的 1.70 倍

轴力和弯矩均由同一时刻的有符号实体应力分量积分。筋束的弯矩单独核算，不能重复分配给混凝土。

按固定外径圆环截面公式，截面模量对壁厚的对数导数在钢侧为0.9763，在混凝土侧为0.7022。这两个数是截面几何导数，整塔动力响应还受刚度、质量和变形协调影响。

原有G50、G60仅做钢塔底部候选截面的几何检查。板厚、壁厚和整塔高度对应不同问题，不能由一帧应力直接确定修改尺寸。

对应讨论时段　12:52–15:25、42:45–45:53

资料　[同帧受力和计算依据](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8119091952)　[钢塔底部候选几何及其范围](https://github.com/g2066203208-beep/voxel-frontier/blob/cb2ea8728563de079ba5655591d02ee814cee6fc/research/wind-tower/cloud-completion-20261223/connection-design-20261224/README.md)

## 第 52 页　已有结构参数与构造方案各自改变了什么？

表中的正负变化率是在相同阻尼、相同时刻比较两种预压配置。它们不是阻尼变化本身的直接增幅。早期每束8、9、10股的比较来自降阶模型，不与A100实体应力合并排名。

预应力以1267.2、1280和1292.8 MPa三档做局部差分。过渡带厚度用正负0.5%和正负1%检查斜率对步幅的依赖，另有按对数刚度梯度设计的中间厚度。

连接条件另见第25页。钢混承托接触的预压结果异常，尚不能据此给出可靠的界面参数排序。

对应讨论时段　42:45–45:53

资料　[早期降阶对照，第四章表4-5至4-9](https://github.com/g2066203208-beep/voxel-frontier/blob/cb2ea8728563de079ba5655591d02ee814cee6fc/research/wind-tower/cloud-completion-20261223/paper/v17/manuscript-advisor-v31.json#L9096-L9384)　[原研究方案第七项](https://github.com/g2066203208-beep/voxel-frontier/blob/cb2ea8728563de079ba5655591d02ee814cee6fc/research/wind-tower/cloud-completion-20261223/paper/advisor-report-20261226/02-research-approach.md#L29-L33)　[预应力对照](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8095324078)　[同几何材料试验](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8109929782)　[过渡带厚度对照](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8120210662)　[原塔过渡区结果核查](https://github.com/g2066203208-beep/voxel-frontier/blob/d6fbca68b1f481e8497afcf4b6c36367a449b82d/research/wind-tower/cloud-completion-20261223/paper/v18/stage2-local-E-results-20261228/balanceA100/README.md)