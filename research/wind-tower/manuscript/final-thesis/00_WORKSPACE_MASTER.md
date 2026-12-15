# 论文科学问题与章节装配总控

## 2026-12-15｜现行论文研究主线（导师指导后，优先于下方历史方案）

用户明确要求执行两位导师最新会议意见。依据[会议纪要](https://github.com/g2066203208-beep/voxel-frontier/blob/main/research/wind-tower/governance/ADVISOR_MEETING_REVIEW_20261215.md)和[落实矩阵](https://github.com/g2066203208-beep/voxel-frontier/blob/main/research/wind-tower/governance/ADVISOR_IMPLEMENTATION_V31_20261215.md)，现行论文暂定题目：《风与地震荷载作用下钢—混凝土混合式风力机塔筒动力响应及结构性能研究》。

**唯一现行研究正文**：[V31在线正文源](https://github.com/g2066203208-beep/voxel-frontier/blob/main/public/thesis-studio/editor-data/manuscript-advisor-v31.json)。原疲劳研究、历史七章提案、既有模型与计算全部保留；本条不授权修改冻结模型、重复求解或合并PR。下方旧Q3/Q4、疲劳驱动章节及七章建议仅为历史沿革，不再作为现行论文主线。

现行科学问题：
- Q1：高耸混塔的结构与动力学模型如何建立和验证，质量、刚度、RNA惯性等效及初始预压的差异如何影响频率与振型？
- Q2：不同风况、地震动强度及机组状态下，荷载如何确定，确定性组合作用与概率设计组合如何区分？
- Q3：在可比条件下，风荷载、地震作用及组合作用如何影响混塔的整体动力响应、不同响应指标及控制部位？
- Q4：钢—混凝土过渡连接区的传力、应力集中及可能损伤机制是什么，如何据真实薄弱部位开展针对性改进并验证？

现行六章职责：1绪论；2有限元建模与验证；3风与地震荷载模型；4三类作用下整体动力响应；5钢混过渡区受力、薄弱机制及结构改进；6结论与展望。第五章尚未取得真实局部破坏及改进验证，不能视为完成。嘉鱼仅为风环境背景，非已确认实际机组场址。疲劳不再作为独立主章。术语统一为风荷载作用、地震作用及组合作用，不默认双向耦合。分工约束按AGENTS执行。


> [!IMPORTANT]
> **本文件负责科学问题和章节装配；每次写入前的进度/交接入口是[论文指挥室](../../governance/COMMAND_ROOM.md#read-before-write)。** 当前完成状态、已完成成果和下一责任人不在这里重复维护。用户原七章Word、后期六章重构稿、新增地震方案按版本区分；旧日期的待办不得当成当前未做。
> 研究范围以用户最新授权与T079最新METHOD_PLAN为准，科学结论须回指原始证据。下方保留方案沿革，不授权重复运行已完成计算。

## 2026-10-28 地震研究与六章主线的关系

现有Q1–Q4及六章正文暂不更改。地震研究拟新增有条件科学问题：在同一158m参考混塔和经验证的重力/有效预应力初态下，地震及风震同施怎样影响接缝、PT和RNA响应；由此增加的抗震约束是否改变原风致材料疲劳驱动的优化结果。嘉鱼ERA5只提供风气候研究数据，并非已确认安装工址，不要求地震记录来自嘉鱼。选定有依据的参考设计谱和代表性实测双水平记录进行参数化研究，不声称嘉鱼实址抗震合规。完整试验方法、期刊原页、运行门禁见[现行T079地震方法方案](../../experiments/T079/METHOD_PLAN.md)顶部。

仅在地震E及同状态W/WE原生结果可靠后，建议将学位论文扩为七章：第1–4章保留现有绪论、模型、随机风及完整材料疲劳，第5章地震与风震响应，第6章带地震约束的疲劳优化，第7章结论。当前六章保持正式状态；地震求解仍为0次，12阶段0/12，不能更改冻结T057/T070。

## 2026-10-21 新增地震范围与正式记录入口

用户已要求在嘉鱼研究基础上增加抗震验算与风震研究，并要求全程GitHub记录。当前入口：[T079](../../experiments/T079/README.md)。

T079完成进度核查、文献检索和方法提案；尚无新增地震求解。现存六章正文保留，七章仅为新增地震后的装配方案，原疲劳与优化主线保留。旧文字中的“不得扩框架”不再禁止用户新授权的地震支路；Simpack仍不回到production。

GitHub为任务、过程、依据、状态和验收入口；D盘为工程工作副本。先登记task与RUN卡再正式执行，每阶段提交并核验远端；失败/HOLD与大文件hash/存放位置也要记录。当前模型/初态/配筋门禁没有因上传而通过。

> 状态：**CANONICAL**  
> 本文件替代旧七章MASTER、旧优化路线、旧“全论文超级提示词”和中间版五章规划。  
> 本文件定义带日期的论文装配方案；调度/进度见指挥室，真实完成情况以对应RUN和原始证据核对。用户新增地震授权覆盖旧范围限制。

## A. 唯一研究对象

本文研究的是：

**DTU 10 MW公开参考风机 + 158 m预应力混凝土—钢混合塔架的可追溯组合研究模型。**

必须始终区分：
- DTU官方参考风机；
- 何泽瑜2024 158 m混塔原型；
- 本文T057精细Abaqus候选；
- 本文OpenFAST/ROSCO模型；
- 嘉鱼ERA5场址背景。

不得把它们写成一个“官方10 MW嘉鱼实机原型”。

## B. 四个科学问题

**Q1 模型可信性**  
如何建立10 MW—158 m混塔精细有限元模型，并通过来源、质量、惯量、初始状态、Modal、Flex、网格和连接等证据证明其可用于局部应力研究？

**Q2 随机整机载荷**  
嘉鱼长期风背景下，不同风速、湍流模型和随机seed如何影响整机运行状态、塔架随机载荷、频域响应和load-DEL？

**Q3 材料疲劳**  
长期正常运行风下，混塔哪个材料、哪个高度、哪个方位控制疲劳；预应力/mean stress、wind-bin probability和随机样本如何共同决定累计damage？

**Q4 疲劳驱动结构优化**  
在不破坏频率、位移、强度、预应力和接缝服务性能的前提下，哪些结构参数最有效地降低控制疲劳damage并兼顾结构质量；优化方案经高保真独立复核后能获得多大真实改善？

## C. 六章职责

- Ch1：文献证据 → 研究不足 → Q1–Q4；
- Ch2：T057精细模型 + 分层V&V；
- Ch3：ERA5/TurbSim/OpenFAST/ROSCO + 多seed + load-level screening；
- Ch4：局部应力 + 分材料疲劳 + 长期概率；
- Ch5：由Ch4控制机理驱动的参数敏感性 + 多目标结构优化 + 高保真复核；
- Ch6：只回收已证明结论、创新、边界和展望。

## D. 当前结构模型

当前唯一继续送Abaqus验收的候选：

`experiments/T057/inputs/BASE001_T057_EVIDENCE_RECONCILED_HRB335_Q345_PTBF8_CONTACT_RNA_R2.inp`

T053只作为历史He-aligned/BF1/spring-joint对照。

T057当前不叫“最终模型”，因为尚未完成native solver验证。

## E. 当前计算门禁

**G1 — T057结构V&V**
- native Data Check；
- Gravity+PT+contact equilibrium；
- independent mass/CG/J；
- 30-mode Modal；
- Flex-X/Z；
- relevant mesh convergence。

**G2 — 场址与随机风**
- ERA5 QC/HubHt probability；
- TurbSim grid/spectrum/transient；
- DLC1.2正式fatigue wind bins。

**G3 — OpenFAST/ROSCO**
- model/controller identity；
- operability；
- multi-seed statistics；
- PSD/1P/3P。

**G4 — load screening**
- channel/hash/window/parser；
- rainflow/load-DEL；
- S03/S04 source-divergence closure；
- multi-QoI control-case union。

**G5 — OpenFAST→Abaqus**
- free-body/load ownership；
- coordinate/reference point；
- force/moment conservation；
- independent global-response check。

**G6 — local fatigue input**
- control-region screening；
- concrete/PT/steel local stress histories；
- peak vs physical averaging；
- mesh/extraction convergence。

**G7 — material fatigue**
- DLC1.2/NTM wind bins；
- multi-seed convergence；
- range+mean+count；
- material-specific fatigue model；
- site probability；
- Miner annual/design-life damage。

**G8 — fatigue-driven optimization**
- control-mechanism-driven variables;
- DOE/LHS sensitivity;
- surrogate validation;
- NSGA-II Pareto search;
- representative high-fidelity recheck.

**G9 — final evidence**
- every quantitative conclusion → RUN + FIG/TAB；
- every external method/parameter → REF/STANDARD/OFFICIAL；
- final six chapters → DOCX。

## E2. OpenFAST高度身份硬规则

- 正式36工况 = **158 m混塔OpenFAST模型**。
- DTU/第三方OpenFAST参考基准中的 `TowerHt=115.63 m` 仅属于参考/适配模型，不属于本文正式36工况。
- 任何基于115.63 m向158 m做高度映射的31段内力、应力或配筋结果均不得进入active evidence chain；旧结果只保留在archive。
- 31段配筋输入须来自158 m模型同一工况的N/M/V/T。T071/T072四控制工况31段六分量已完成并归档，先继承并核适用性；只有新增支路或缺失通道才补采。

## F. 证据规则

每一个实质内容必须属于：
- SOURCE：研究对象原始资料；
- REF：同行评议/学位论文；
- STANDARD：标准；
- OFFICIAL：官方软件/数据文档；
- RUN：本文真实计算；
- FIG/TAB：本文真实可追溯结果。

外部方法不能替代本文RUN；历史benchmark不能冒充final result。

## G. 疲劳硬规则

- load-DEL ≠ material fatigue life；
- concrete/PT/steel不得统一用一个m值；
- CDP DAMAGEC/DAMAGET ≠ Miner fatigue damage；
- concrete fatigue必须保留mean/reference stress；
- PT用真实平衡后的有效应力，不直接把1280 MPa名义输入当运行均值；
- steel weld只有在细节/网格/应力定义成立时才能做hot-spot fatigue；
- 绝对20年寿命只有在wind probability、material model和local stress全闭合后才能给出。

## H. 文献主线

Ch2：REF008、REF061、REF005、REF010、REF039 + 标准/接缝文献。  
Ch3：REF080、REF090、REF093、REF046、REF009 + IEC/TurbSim/OpenFAST官方。  
Ch4：REF018为第一主参考；REF007为强二级学位论文参考；REF002、REF023、REF041、REF143、REF036分材料/连接补充。  
Ch5：REF002、REF004、REF020、REF021、REF022、REF033为优化主线；算法只作工具，重点是疲劳机理驱动变量选择与高保真复核。

文献原图只作为方法证据，不作为本文结果。

## I. 永久退出当前主线

- Simpack生产路线；
- 旧七章结构；
- 载荷映射独立成章；
- 与疲劳主线无关、为凑工作量而独立扩张的“大而全”优化路线；
- 为凑工作量把所有材料全部做寿命；
- 为复杂而复杂的双向耦合。

## J. 目录治理规则

- 活动正文只有6章；
- 被替代路线移动到`archive/`；
- `audit/`只作历史追溯；
- `experiments/`不因体量大而删除真实证据，但必须由README分级；
- 同SHA重复文件只保留一个正式实体；
- “FINAL/VALIDATED”文件名不代表科学状态；
- 当前调度与完成摘要统一进入指挥室；`00_STATUS.md`保留章节阶段记录，governance和registry提供模型/结果证据。
