# 12 月讨论后阶段汇报讲稿

梁宇　2026 年 12 月 28 日

建议围绕三个问题汇报。哪些荷载更不利？哪些截面或构件控制？加强措施能否同时改善各部位受力？

如发言时间有限，建议主讲第 1、2、4、5、6、8、9、10、12、17、18、21、25、26、27、28 页，其余页备查。

## 第 1 页　风与地震荷载作用下钢—混凝土混合式风力机塔筒动力响应及结构性能研究

两位老师好，我是梁宇。今天按上次讨论的意见逐项回复，重点讲这段时间的实际计算、改变了哪些判断和接下来需要验证什么。

论文已把重点放在高塔整体动力响应和钢混结合部，取消疲劳专题。

核查资料　[阶段回复](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/cloud-completion-20261223/paper/v18/meeting-20261227/REPLY.md)

## 第 2 页　三阶段研究目标、现有证据与下一步

老师要求突出高塔沿高度的响应特点，并根据钢混结合部受力提出改进，再用三类作用复核。我分三阶段做，分阶段是我采用的研究方法。

第一阶段已有代表风、地震与组合样本，固定双轴的谱适配与场址条件仍待核实。第二阶段把预应力和材料作用与网格、采样误差分开。第三阶段已有方案对照，尚不能证明哪一种在各类荷载下都占优。

第四章回答哪些荷载控制整塔和交界。第五章回答为什么会出现不同的控制位置，以及加强后不利需求有没有转移。

核查资料　[意见逐条回复](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/cloud-completion-20261223/paper/v18/meeting-20261227/REPLY.md)　[无量纲比较](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/cloud-completion-20261223/paper/v18/DIMENSIONLESS_SENSITIVITY.md)

## 第 3 页　实际计算模型中的钢混交界

我重新检查了这次实际运行的输入文件。31 节混凝土筒上方是法兰和 4 节钢筒，风轮和机舱采用简化梁及质量单元，塔底固定。

普通钢筋的材料名在输入文件中出现，但没有实际赋给单元。已分别说明工程构造和计算简化。重力平衡后筋束合力为 48.901 MN。

核查资料　[输入核查](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/cloud-completion-20261223/paper/v18/MODEL_EVIDENCE.md)　[原生网格图](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/cloud-completion-20261223/paper/v18/native/README.md)

## 第 4 页　一阶频率的文献对照与整机前四阶振型

何泽瑜学位论文表 3-4 给出一阶模拟频率。这里用对应的原型复现模型做对照，不能把约 0.8% 的偏差套到详细整机模型上。

A100 的第一、二阶是近频弯曲振型，第三、四阶由叶片运动主导。图中是 MODAL_30 的原生输出。90 阶另用于响应取样核查。

核查资料　[频率与模态分量](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/seismic-audit-20261224/native-prep-21-v3/serial-20261226/advisory_audit_20261227/mode30.csv)　[文献表号与复现结果](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/cloud-completion-20261223/paper/advisor-report-20261226/04-completed-work-and-findings-20261227.md)

## 第 5 页　截至 12 月 28 日 09:16 的荷载计算与核查进度

已核验的结果中，50、40、25 m/s 分别有 12、4、4 项，六档较低风速待算。

固定风轮六分量和风速脉动，将切变指数从 0.118 增至 0.297。四个风样中，塔身风阻在塔底和交界处的外力矩峰值分别降低 9.70%～12.06% 和 2.57%～3.27%。这里考察的是塔身风荷载贡献，尚不能据此判断整机动力响应。

长时动力风进度仅统计 A100 新队列，与既有机组气动计算分开。我复核了 36 组运行风输出。11.4 m/s 下，极端湍流相对正常湍流的塔底弯矩脉动均方根提高 37.90%。

新地震组包含线性重建，八度罕遇 7 条和七度设防 2 条对应原生解。另保留旧七度罕遇两构造 14 项及八度 EQ05 两项，未与新队列合并计数。

运行组合取 3 档风速和 7 条记录。停驻组合依据已冻结的 15 个风样和 7 条记录，取正反两向和 3 个起震时刻，不能计作 630 次原生求解。

固定轴偏差限值为项目暂定的 20%。八度罕遇 R05 在一阶周期附近谱值偏大，158 m 顶环位移约 8.223 m。这条记录用于说明长周期敏感性。

核查资料　[原生进度及证据](https://github.com/g2066203208-beep/voxel-frontier/issues/52)　[地震方向和组合统计](https://github.com/g2066203208-beep/voxel-frontier/blob/e107fabab068f9b15c186abcceb0e987de2ae275/research/wind-tower/cloud-completion-20261223/paper/v18/phase1-effects/hazard_metrics/HAZARD_METRICS.md)　[长周期谱复核](https://github.com/g2066203208-beep/voxel-frontier/blob/e107fabab068f9b15c186abcceb0e987de2ae275/research/wind-tower/cloud-completion-20261223/paper/v18/phase1-effects/code_basis/README.md)　[运行风原始输出复核](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/cloud-completion-20261223/paper/v18/INFLOW36.md)

## 第 6 页　50 m/s 偏航对照中，机组加速度降低，交界弯矩增大

响应比采用同一项正值的极值。预应力筋取最低轴向应力，其余取上限峰值。增大组数指正偏航结果高于负偏航的样本对数。

计算式为 G=100×{exp[Σln(R正/R负)/n]−1}%。范围按每次删去一对计算，用于检查对单一样本的依赖程度，不能解释为置信区间。

机组参考点位于 160 m，与 158 m 的塔顶环分开取值。六组均显示加速度与局部需求变化方向相反，后续须分别保留控制工况。

核查资料　[六对风场的响应比](https://github.com/g2066203208-beep/voxel-frontier/blob/e107fabab068f9b15c186abcceb0e987de2ae275/research/wind-tower/cloud-completion-20261223/paper/v18/phase1-effects/wind_metrics/WIND_SECTION.md)　[逐对剔除](https://github.com/g2066203208-beep/voxel-frontier/blob/e107fabab068f9b15c186abcceb0e987de2ae275/research/wind-tower/cloud-completion-20261223/paper/v18/phase1-effects/wind_metrics/robustness.csv)　[相关文献及方法边界](https://github.com/g2066203208-beep/voxel-frontier/blob/e107fabab068f9b15c186abcceb0e987de2ae275/research/wind-tower/cloud-completion-20261223/paper/v18/phase1-effects/wind_metrics/SOURCES.md)

## 第 7 页　40 m/s 偏航对照中，两组交界应力均升高

这四个工况中，第二风场正偏航为补算，其他三项沿用已有结果。两组中机组加速度一增一减，但四个局部区域的应力峰值均上升。

第一个风场的塔顶环加速度在粗采样下甚至会改变变化方向。第二风场在 48 个法兰积分点核对了 345 600 个中间时刻分量。支座反力超出预设复核线，基底弯矩只用原生帧。

这两组比较采用正负 20 度偏航。与上一页的正负 8 度对照不能分离出纯风速效应。

核查资料　[40 m/s 配对与输出间隔](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8123271610)

## 第 8 页　25 m/s 下，正常湍流和极端湍流的响应差异

第 6 号的两种湍流输入均在各自 6 个样本中产生最大的外荷载合矩。

第 6 号风样中，按塔顶环位移峰时读取法兰弯矩增量，变化率为 −10.07%。按弯矩自身峰值比较，变化率为 +5.66%。

第 6 号风样取 160 m 机组参考点 0.005 s 序列。局部响应按 30 阶模态逐步恢复至 0.005 s，支承弯矩采用 0.05 s 原生反力。预应力筋取最低轴向应力，其余取峰值。

在 112 m 处，11.4 m/s 的一个极端湍流样本的外荷载合矩峰值为 97.298 MN·m，高于 25 m/s 六个同类样本的最大值 95.456 MN·m。这个单样本反例说明不能只按风速大小筛选，不能推断 11.4 m/s 工况的结构响应一定更高。

按第 1 至 6 号种子逐对比较输入，极端湍流相对正常湍流的外荷载合矩峰值在基底与 112 m 处几何平均变化率为 +10.50% 和 +12.67%。外荷载合矩不能替代有限元截面弯矩。

第 6 号样本的法兰截面弯矩增量变化率为 +5.66%，法兰外区等效应力变化率为 +6.36%。

仅比较已核验配对。

核查资料　[输入与响应对照方法](https://github.com/g2066203208-beep/voxel-frontier/blob/e107fabab068f9b15c186abcceb0e987de2ae275/research/wind-tower/cloud-completion-20261223/paper/v18/phase1-effects/wind_metrics/WIND_SECTION.md)　[第 6 号极端湍流计算与核验](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8124803444)　[配对进展](https://github.com/g2066203208-beep/voxel-frontier/issues/52)

## 第 9 页　七条记录中，机组加速度的方向漏估率中位数为 16.29%

在同一地震水准内保持记录不变，按幅值比计算 ln(Y八/Y六)/ln(a八/a六)。多遇、设防、罕遇三组的记录不同，不能直接用跨水准差异评价同一因素。

八度罕遇 7 条记录每隔 15 度旋转一组双水平分量。漏估率为 100×[1−原向峰值/方向最大峰值]%。机组绝对加速度中位漏估 16.29%，最大 33.04%。

局部方向结果来自 119 个积分点，间隔约 0.05 s。调幅结果依据 0.005 s 重构序列。两组分别归一化，不能交叉作分母。

核查资料　[地震输入及方向比较](https://github.com/g2066203208-beep/voxel-frontier/blob/e107fabab068f9b15c186abcceb0e987de2ae275/research/wind-tower/cloud-completion-20261223/paper/v18/phase1-effects/hazard_metrics/HAZARD_METRICS.md)　[分记录方向结果](https://github.com/g2066203208-beep/voxel-frontier/blob/e107fabab068f9b15c186abcceb0e987de2ae275/research/wind-tower/cloud-completion-20261223/paper/v18/phase1-effects/hazard_metrics/audit1/angles_by_record.csv)　[调幅结果](https://github.com/g2066203208-beep/voxel-frontier/blob/e107fabab068f9b15c186abcceb0e987de2ae275/research/wind-tower/cloud-completion-20261223/paper/v18/phase1-effects/hazard_metrics/audit1/elasticity_summary.csv)

## 第 10 页　单风、单震和组合作用下的整塔与交界响应

两类时程按原幅值同步输入。复核时按同点、同方向先相加各分量，再计算应力不变量。平衡态和地面加速度各计一次，不能把两个分项峰值直接相加。

在年最大值独立且平稳的假设下，5 年及 10 年一遇事件在 20 年内至少超越一次的概率约为 98.85% 和 87.84%。它们不等于风和地震同时发生的概率，也不能充当幅值系数。

这里比较研究情景，设计组合仍要核对场址、机组状态和规范条文。其他方向与起震时间的时程重建与这三步原生计算分开统计。

核查资料　[三步时程及峰值](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/seismic-audit-20261224/native-prep-21-v3/serial-20261226/operating_20261226/README.md)　[概率说明](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/cloud-completion-20261223/paper/v18/meeting-20261227/REPLY.md)

## 第 11 页　同一时刻，地震作用如何改变混凝土顶节受力

上一页三个独立峰值中，单风和组合的 C31 峰值很接近。为看清地震的实际贡献，我选取组合步绝对加速度峰值邻近的场输出时刻，重新查看受力。

此处的 27% 是第 87 秒两个截段空间最大值的比较，最大值的位置可以不同。不能将这一比值视为全时段最大放大率或直接作为同一材料点的应力增量。

核查资料　[逐帧响应](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/seismic-audit-20261224/native-prep-21-v3/serial-20261226/operating_20261226/native_frames.csv)　[三步作业](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/seismic-audit-20261224/native-prep-21-v3/serial-20261226/operating_20261226/README.md)

## 第 12 页　钢塔底节在交界弯矩最大时应力更高

同一工况下，塔顶环最大位移为 2.063 m。若只看这时的云图，钢塔底节应力低于弯矩最大时的数值。两图峰值位于不同的单元。

应力采用重力平衡末态与模态扰动的同点六分量之和。图例上下限为显示设置，数值以积分点核查记录为准。

核查资料　[同帧图和极值定位](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/cloud-completion-20261223/paper/v18/native/README.md)　[截面传力对照](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/cloud-completion-20261223/paper/v18/AXIAL_TRANSFER.md)　[三类作用结果](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/seismic-audit-20261224/native-prep-21-v3/serial-20261226/operating_20261226/README.md)

## 第 13 页　法兰内外区的控制时刻也有差别

按积分点半径 2.35 m 分区。外区峰值为 154.520 MPa，内区峰值为 354.028 MPa。55,296 个积分点的场数据与 48 个加密时程监测点不混用。

应力采用重力平衡末态与模态扰动的同点六分量之和。图例上下限为显示设置，数值以积分点核查记录为准。

核查资料　[同帧图和极值定位](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/cloud-completion-20261223/paper/v18/native/README.md)　[截面传力对照](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/cloud-completion-20261223/paper/v18/AXIAL_TRANSFER.md)　[三类作用结果](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/seismic-audit-20261224/native-prep-21-v3/serial-20261226/operating_20261226/README.md)

## 第 14 页　混凝土顶缘受拉区随截面弯矩变化

从 143 个代表截面中取临近交界的三个截面。截面力由应力积分近似得到，三个截面的高度、离散方式和穿筋情况不同，不能将弯矩差简单解释为传力损失。

应力采用重力平衡末态与模态扰动的同点六分量之和。图例上下限为显示设置，数值以积分点核查记录为准。

核查资料　[同帧图和极值定位](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/cloud-completion-20261223/paper/v18/native/README.md)　[截面传力对照](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/cloud-completion-20261223/paper/v18/AXIAL_TRANSFER.md)　[三类作用结果](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/seismic-audit-20261224/native-prep-21-v3/serial-20261226/operating_20261226/README.md)

## 第 15 页　混凝土顶节网格加密后，受拉区仍在顶缘

前三页是原构造基准离散。本页单独比较细化后的两套网格，不能与前面的 26.157 MPa 混作同一模型。

法兰厚度方向从 3 层加密到 6 层后，外区应力峰值上升约 13.10%。随后钢塔周向从 24 段改为 48 段，该峰值下降约 12.50%。这正是需要保留网格敏感性结论的原因。

当前混凝土采用弹性本构，顶缘受拉指向后续核查位置，不能从图中确认已有裂缝。

核查资料　[网格研究](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/seismic-audit-20261224/native-prep-21-v3/serial-20261226/stage2_identification_20261226/README.md)　[同帧传力](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/cloud-completion-20261223/paper/v18/AXIAL_TRANSFER.md)

## 第 16 页　从塔顶位移峰值看结合部，会漏掉哪些响应？

我担心只看塔顶位移最大的那张图会遗漏结合部最不利的受力状态，就把选时与验算分开。先只用位移，按两端节点环的拟合转角之差选帧，再到全时程应力表中检验。

这些时程包括15条停驻风、7条八度罕遇候选单震、11.4 m/s和D05的单风、单震及组合三步。部分时程共享输入，表中的条数不能当成概率。

在约0.25秒的保存间隔内，25条转角差峰值均与交界弯矩增量模峰值同帧。这个结果只涉及峰时，不表示方向和幅值相等。筋束峰值命中从17条减到8条，说明不同对象需要各自保留控制时刻。

核查资料　[固定比较方法](https://github.com/g2066203208-beep/voxel-frontier/blob/2652983206ab1c8db1f8dfcdb09d92bfc171c986/research/wind-tower/cloud-completion-20261223/paper/v18/selection/DESIGN.md)　[标准库重新核算](https://github.com/g2066203208-beep/voxel-frontier/blob/2652983206ab1c8db1f8dfcdb09d92bfc171c986/research/wind-tower/cloud-completion-20261223/paper/v18/selection/verified.json)　[逐案时刻](https://github.com/g2066203208-beep/voxel-frontier/blob/2652983206ab1c8db1f8dfcdb09d92bfc171c986/research/wind-tower/cloud-completion-20261223/paper/v18/selection/times.csv)

## 第 17 页　保持 11.4 m/s 运行风，更换地震记录后两峰可以同步

同一风样下，D07 的两项响应同时达峰。D05 的时差不能作为普遍的选帧提前量。

三档运行风与七条记录交叉，位移与加速度峰值各有 17 组超过相同窗口的较大单项峰值，其中 15 组两者均超过。D05、D07 配同一运行风另作了原生同步检验。

将全部记录截成最短的 77.970 s，9.343881 m/s 配 D04 的加速度会低估 49.31%。主结果保留每条波的完整时长。

核查资料　[D07 同步检验](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8119590457)　[窗口敏感性](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8121701312)

## 第 18 页　法兰截面弯矩增量与组合放大率由不同工况控制

这 504 条属于前述 630 条停驻重建记录。先在同一时间轴逐分量叠加，再求弯矩模及其峰值。

R07 对应的两个单项幅值接近，组合放大率达到 73.29%。R05 下单震增量更大，即使相对放大率仅为 12.43%，组合需求仍达到 384.740 MN·m。

低估率按两种选样对应的绝对需求之比计算。分别保留放大率和绝对需求的控制工况，下一步用相同荷载检验构造。

核查资料　[同窗重建及分项控制](https://github.com/g2066203208-beep/voxel-frontier/blob/e107fabab068f9b15c186abcceb0e987de2ae275/research/wind-tower/cloud-completion-20261223/paper/v18/phase1-effects/hazard_metrics/HAZARD_METRICS.md)　[配对统计和控制时刻](https://github.com/g2066203208-beep/voxel-frontier/blob/e107fabab068f9b15c186abcceb0e987de2ae275/research/wind-tower/cloud-completion-20261223/paper/v18/phase1-effects/hazard_metrics/aligned/aligned.csv)

## 第 19 页　增加结合部转角信息后，哪些应力峰值仍会漏掉？

增加一帧本来就可能改善峰值估计。所以我把两种方法都限制为最多两帧，重合只算一次。蓝圈选基础反力矩，橙色菱形选交界两环转角差，横轴越靠左漏估越小。

每个风场成对比较正负偏航的不利结果，六组中两侧指标均有五组改善、一组不变。七条地震中有三条改善、四条不变。

R01尤为重要。交界弯矩的峰值恰好取到了，钢塔底节的应力还差6.575 MPa。不能把取图方法当成验算方法，尤其不能据此宣布加厚或换材已解决问题。

核查资料　[逐案比较](https://github.com/g2066203208-beep/voxel-frontier/blob/2652983206ab1c8db1f8dfcdb09d92bfc171c986/research/wind-tower/cloud-completion-20261223/paper/v18/selection/score.csv)　[每组统计](https://github.com/g2066203208-beep/voxel-frontier/blob/2652983206ab1c8db1f8dfcdb09d92bfc171c986/research/wind-tower/cloud-completion-20261223/paper/v18/selection/summaries.csv)　[组内配对](https://github.com/g2066203208-beep/voxel-frontier/blob/2652983206ab1c8db1f8dfcdb09d92bfc171c986/research/wind-tower/cloud-completion-20261223/paper/v18/selection/comparisons.csv)

## 第 20 页　内环加厚后，全板峰值降低而外区应力升高

本页图示为另一组 70 m/s 静力风，不能套用下方 10 对动力样本的百分比。这组静力结果同样显示内外区变化方向相反。

IR120 同时改变内环厚度、筋端位置和板材屈服输入，法兰增重约 1.22 t。这个对照评价的是成套构造，不能把差别全部归于板厚。

我继续沿交界两侧核查受力转移，并用同几何的材料对照分离参数影响。

核查资料　[动态配对结果](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/cloud-completion-20261223/paper/v18/structure_tradeoffs.csv)　[稳态风保留归档](https://drive.google.com/drive/folders/1f30K_MdxBpdqn1pnLRWejynF6ftF8nvW)

## 第 21 页　内环加厚对相邻钢塔和混凝土的影响有多大？

同一静力步下把原构造和加厚改造的上下塔段放在一起。厚度变化对钢塔底节与混凝土顶节的影响小于对法兰本身的影响。

这里比较的是两个节段的空间最大值。三类动力工况与这组稳态风的配对结果分开汇总。

核查资料　[两构造的稳态风原生归档](https://drive.google.com/drive/folders/1f30K_MdxBpdqn1pnLRWejynF6ftF8nvW)

## 第 22 页　调整法兰过渡厚度后，总应力与风致增量变化相反

加厚 20 mm 是两套既有构造的差异。我从内区周向弯矩和外区应力代价出发，检验另一项单独的几何改变。

图中 M、F 表示两种控制姿态。调整过渡刚度后，局部需求的峰值位置会转移。仅查看原控制位置可能误判增量的变化方向。钢侧和混凝土侧峰值也有小幅增加。

这些结果支持比较板厚变化的机制，尚未确定推荐构造。

核查资料　[过渡带厚度方案](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8120210662)

## 第 23 页　保持板厚不变，提高屈服强度能否改善预压状态？

预压阶段已经出现局部等效塑性应变，因此我把初态和动力增量分开。图中给的是预应力平衡末态的积分点峰值，颜色受外推显示影响。

Q420N 是对 100 mm 板材的参数假定。本次三层法兰的材料对照与六层法兰的初应力敏感性是两个独立试验。不能把两组百分比相加，也不将塑性应变称为混凝土损伤。

核查资料　[同厚度材料对照](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/seismic-audit-20261224/native-prep-21-v3/serial-20261226/stage2_material_20261227/material_effect.md)　[预应力独立对照](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/seismic-audit-20261224/native-prep-21-v3/serial-20261226/stage2_identification_20261226/pt_analysis.md)

## 第 24 页　三类作用下，材料调整对动力需求的改善有限

图中比较同一分析时刻的总应力。下方另按相同 48 个测点的完整时程取峰，用内区峰值除以各模型自己的屈服输入。

材料调整后预压阶段塑性应变减小，平衡状态中的应力起点却升高。组合时内区监测峰值从 354.80 增至 399.85 MPa，名义比值小幅下降但仍超过 1。

这里是线性动力筛查。实际屈服过程和接触开口还要在经过验证的局部模型中判断，现阶段不推荐定型。

核查资料　[材料对照的监测点与全板时程](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/seismic-audit-20261224/native-prep-21-v3/serial-20261226/stage2_material_20261227/material_effect.md)

## 第 25 页　三类动力作用下，交界各部位的响应如何变化

以相同荷载下的原构造峰值为分母，逐对计算改进后峰值的相对变化。各部位均用自己的物理量归一化，不将不同应力与位移直接相加。

这 10 对来自早期配套动力计算。单震只有 1 对，不能将这一列外推到全部地震记录。筋力变化与初始筋力差别接近。

所以现阶段需要优先检查钢塔底节向法兰外区传力的位置、混凝土顶缘和预压后的应力状态，再评价局部加强的收益。

核查资料　[逐案结果](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/cloud-completion-20261223/paper/v18/structure_tradeoffs.csv)　[三类工况的中位数](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/cloud-completion-20261223/paper/v18/structure_by_load.csv)

## 第 26 页　法兰下方混凝土截面整体受压，外排仍有局部受拉

径向拉压差在预压和重力平衡后就已形成。截面的整体弯压应力不能代表承托附近的径向分布。

我另把承托面改为可分离接触。预压结束时开距已有约 22 mm。56 m/s 试算出现过大局部变形，70 m/s 没有取得满载解。两项都只作为模型诊断。

这两次改变的是连接假定，属于第二阶段。同一风速不增加风样数量。109.2 m 的混凝土水平缝与 112 m 的钢混承托面分开讨论。

核查资料　[承托区应力与接触边界](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8121994969)　[水平接缝辅助试算](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8121575375)

## 第 27 页　下一步安排和拟请两位老师讨论的问题

近期的主要困难是场地长周期谱值、法兰外区对网格的敏感性，以及如何在局部模型保持整塔预压平衡和传力条件。

我准备以同一参考点的三向力和三向力矩与金宇辉核对塔筒和基础边界。局部模型通过平衡与边界复核后，再做最少必要的非线性工况和加强方案复验。

计划 1 月底汇总论文修改稿，2 月根据老师意见和学校安排修订。1 月 8 日为拟议日期。

核查资料　[逐项回复与时间表](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/cloud-completion-20261223/paper/v18/meeting-20261227/REPLY.md)

## 第 28 页　致谢

我建议先把代表荷载与局部边界定清，再用三类作用复核加强效果。请两位老师批评指正。
