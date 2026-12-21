# 风与地震荷载作用下钢—混凝土混合式风力机塔筒动力响应及结构性能研究

**[10 页导师正式回复与后续工作记录](briefing13/README.md)** · [12 月意见对照](ADVISOR_STATUS.md) · [24 页组会版 PPT](paper/v13/meeting/Progress.pptx) · [组会版 PDF](paper/v13/meeting/Progress.pdf) · [逐页讲稿](paper/v13/meeting/Script.md) · [会议预告草稿](paper/v13/meeting/Brief.md)

**V31-R52-15 匿名审阅稿**　2026 年 12 月 21 日　[Issue #52](https://github.com/g2066203208-beep/voxel-frontier/issues/52) · [原任务书](https://github.com/g2066203208-beep/voxel-frontier/blob/255a8f9c5ab4187ac61144dfd511aadcf413a33a/research/wind-tower/governance/ADVISOR_SCOPE_RESET_20261219.md) · [导师原台账](../../2026-12-19-advisor-scope/v08/ADVISOR_REQUIREMENTS_MASTER.csv) · [V12 版本和当时的说明](https://github.com/g2066203208-beep/voxel-frontier/blob/0d92f31740fd5d1b7e6c1ad018ed3178f67e7a67/research/wind-tower/manuscript-history/2026-12-20-multispeed/new21/README.md)

| 交付件 | 可编辑稿 | 预览 |
|---|---|---|
| 六章论文，172 页 | [Word](paper/v15/print/Thesis.docx) | [PDF](paper/v15/print/Thesis.pdf) |
| 导师指导意见逐条回复及学位论文研究进展报告，10 页 | [Word](briefing13/Report.docx) | [PDF](briefing13/Report.pdf) |
| 当前组会汇报，24 页 | [PPTX](paper/v13/meeting/Progress.pptx) | [PDF](paper/v13/meeting/Progress.pdf) |
| 保留的原汇报，21 页 | [PPTX](paper/v13/meeting/Advisor.pptx) | [PDF](paper/v13/meeting/Advisor.pdf) |
| 保留的原回复及发言附表，7 页 | [Word](paper/v13/meeting/Advisor-Reply.docx) | [PDF](paper/v13/meeting/Advisor-Reply.pdf) |

[46 项意见核查](paper/v15/ITEMS.csv) · [六章 104 节研究问题、方法、结果及页码](paper/v15/SECTION_RESULTS.md) · [本版数据及生成过程](paper/v15/README.md)

本版供两位老师讨论。请将本页列出的材料作为 GitHub 研究分支的当前稿。旧版本保留原貌，工作室正式下载文件未替换。封面保留匿名格式。拟议会期未确认，未向外部群发送消息。

## V15 新增研究

[计算依据和数据](boundary15/README.md) · [24 m/s 控制状态](boundary15/control/README.md) · [偏航和停驻荷载](boundary15/parked/README.md) · [七条地震动的五点谱检验](boundary15/seismic/README.md)

24 m/s 为持续发电样本最高档，不能代表所有大风。V15 第 93～94 页增加锁定顺桨下的外荷载。70 m/s、叶轮方位角 30° 时，机舱偏航从 0° 改至 +15°，112 m 处外风合弯矩从 30.429 增至 130.507 MN·m。未据此推算动态应力。第 98 页说明已有地震记录的调幅局限。未重跑既有工况，未增加场址地震事件。正式回复与汇报材料仍为前版。

## V14 研究记录


[续接记录](paper/v14/README.md) · [截面弯矩选帧偏差](paper/v14/selection14/README.md) · [相邻构件](paper/v14/transfer14/README.md) · [原始 ODB 时移分析](paper/v14/history14/README.md)

V14 新增表 5-13（b）和图 5-15，详见 PDF 第 151、156、157 页。导师书面回复与汇报材料仍为上次版本。以下为 V13 的研究背景与交付记录，涉及论文页码请以 V15 逐节索引为准。

## 结论为何改变

历史额定单风及其 EQ04 组合的动力扰动步在静力平衡态之外另有自重项。[原始证据](rated/legacy/evidence.json)和[旧稿更正](rated/MANUSCRIPT_CORRECTIONS.md)列出差异与受影响的表述。V13 排除这组绝对峰值，保留独立的 BF8 筛选及 EQ04 厚度系列。原先按四档风得到的增幅逐档下降结论亦已修正。补入额定风后，混凝土侧弯矩增幅由 11.4 m/s 时的 11.60% 回升至 15 m/s 时的 11.98%。

| 讲授或讨论时段 | 需要回答的问题 | 本版正文与判断 | 仍受哪些条件限制 |
|---|---|---|---|
| 12:52、32:50 起 | 整体指标能否代表交界处 | 4.6.7、4.6.9 及 5.1.2。额定罕遇组合下原构造 112 m 环平均绝对加速度峰值为同采样参考点的 1.81 倍 | 八个观测环不代表逐节点峰值。上下截面间仍有惯性及自重作用 |
| 16:42 起 | 前四阶频率和振型能否复核 | 表 2-9、图 2-11 至图 2-13。区分文献模拟、原型复现、R57 与 R4。正文保留四位小数，计算用未舍入值 | 同构型二至四阶仍缺独立实测对照，不能写成四阶均经实测验证 |
| 18:56 起 | 增强风与震后何种需求控制 | 表 3-33 至表 3-35、表 4-17、表 5-15。整塔比较 9.344、11.4、15、19.202、24 m/s。固定水准换烈度，固定 7 度换水准 | 记录与起震相位固定，场地目标谱存在偏差，不能推为场址设计验算 |
| 23:32、36:34 起 | 服役年限与动力组合如何联系 | 3.6 节及表 4-14 至表 4-15。重现期、20 年超越概率和情景抽样权重分别解释。保留风振前史后施加双水平地震动 | 未将概率乘入幅值。原构造额定单风按同点同刻分量分离 |
| 29:14、42:45 起 | 内环加厚的代价是什么 | 5.2 至 5.5 节。原构造与 IR120 单风、单震、组合分别配对。额定罕遇组合全法兰峰值下降 6.18%，外缘增加 5.89%，按板厚分档的峰值应力比从 1.1453 升至 1.1473 | 线性超限、初始塑性、初始损伤、计算中止和实际破坏须分开判断。换材为辅助对照 |
| 46:45 起及会后提醒 | 如何回复和安排复核 | 书面回复第 1～3 页列所做工作及证据，第 4 页列困难、分工、拟议时间与待议问题，第 5～7 页列逐项对照 | 另一个人的进度待本人确认。实际展示和老师意见以会后记录为准 |

## 结果入口

- [第一批 10 步](resultsA/README.md)与[第二批 8 步](resultsB/README.md)沿用相同构造的平衡态。两个新风场为 15 和 24 m/s，另三档沿用已有气动数据。24 m/s 是运行样本。单震只计一次。
- [额定风 4 步](rated/README.md)比较原构造与 IR120 的两级组合。另补 [IR120 两个动力步](height13/README.md)，合计 24 步。原有七项计算保留，分量重建不作独立求解计数。[42 项降阶组合](../README.md)另列。
- [同窗整体和法兰数据](rated/results/five_speed.csv) · [八环](paper/fig/ring_profile.csv) · [35 段](height13/data/profile_peaks.csv) · [时段效应](height13/data/window.csv) · [同点应力](paper/fig/j13_fields.csv) · [云图原始记录](viewerR/plates_C11.json)。
- [地震及谱](seismic/README.md) · [模型](solve/README.md) · [前期归档](native/README.md) · [H120 原生计算清单](native/H120/dynamic.json) · [分卷复核](native/verify13.py)。GitHub Release 保持草稿权限。按各清单列出的名称和次序恢复。
