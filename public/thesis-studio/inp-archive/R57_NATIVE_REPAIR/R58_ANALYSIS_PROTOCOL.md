# R58 分析协议：R57 原生模型复核后的研究工况与放行门槛
日期 2026-11-30。对象为 R57_NTM_PILOT.inp，Git blob 8cf61e0cd09713ff59df6345291a39e7dd116555；收据 SHA256 5eb50f015b4137af578eeeba3680646f022c5b3bd613c65710d017cf5cd4744f。读取实际 INP 和 stages/trial.json、wind.json、inertia.json 等；20 s 动力未取得最终完成收据。本协议不修改 R57、不代替本地 Abaqus MCP，不宣称规范验收。

## 1. 依据与适用范围
- NB/T 10907—2021 混塔设计，现行范围：混凝土段及钢混连接。https://std.samr.gov.cn/hb/search/stdHBDetailedCNF?id=E1CE5F1D25419A1FE05397BE0A0AAD39
- NB/T 11600—2024 风电场抗震，2024-11-23实施。https://hbba.sacinfo.org.cn/stdDetail/29ad217488ac009f8e2c1e53e7b222f9edddf49d3f8d3dc48628a1e85fb9dd5a 。未取得完整条文，不能代拟具体强制参数。
- IEC 61400-1:2019 §11.6 原版：475年地震危险性，额定正常发电平均运行荷载、额定急停、无风及切出风速停机/空转的运行荷载筛选；时域采用充分代表性模拟。https://iso.ieclist.ink/iec/IEC%2061400%201%20ed%204.0-2019%20PDF.pdf 。当前版本含AMD1:2025及2026-10-29勘误，须取得最新版原条文复核，不声明2019条文必然未变。https://webstore.iec.ch/en/publication/111042 ; https://webstore.iec.ch/en/publication/116398
- Xu et al., Renewable Energy 243 (2025) 122475. https://doi.org/10.1016/j.renene.2025.122475
- Wang et al., Mechanical Systems and Signal Processing (2025) 112583. https://doi.org/10.1016/j.ymssp.2025.112583
- Tan et al., Engineering Structures 336 (2025) 120443. https://doi.org/10.1016/j.engstruct.2025.120443
- Computational Study of Steel–Concrete Hybrid Wind Turbine Tower Seismic Performance. https://doi.org/10.1080/13632469.2022.2121789
- Numerical study of combined seismic and aerodynamic loads ... Structures 60 (2024) 105886. https://doi.org/10.1016/j.istruc.2024.105886
- Time-domain uncoupled analyses for seismic assessment of land-based wind turbines. https://www.sciencedirect.com/science/article/abs/pii/S0141029616302437
- Study on the aerodynamic damping for the seismic analysis of wind turbines in operation. https://www.sciencedirect.com/science/article/pii/S0960148120308855
- Seismic Response Mitigation ... https://doi.org/10.1155/vib/6563460 (文中1%钢、4%预应力混凝土与5%谱分析为该文取值，不直接套用)。
- 太阳能学报 https://doi.org/10.19912/j.0254-0096.tynxb.2020-0556 ; 振动与冲击 https://jvs.sjtu.edu.cn/CN/Y2022/V41/I23/201
- Abaqus 2025 全模型GRAV包括点质量、排除刚性单元，须验证实际惯性覆盖。https://docs.software.vt.edu/abaqusv2025/English/SIMACAEPRCRefMap/simaprc-c-loaddistributed.htm
- Abaqus 材料阻尼与直接积分：https://docs.software.vt.edu/abaqusv2026/English/SIMACAEMATRefMap/simamat-c-dampingopt.htm ; https://docs.software.vt.edu/abaqusv2026/English/SIMACAEANLRefMap/simaanl-c-dynamic.htm
上述检索覆盖重点文献，并非穷尽所有论文；部分仅查到公开摘要，尚未完成全部原文页图核对。

## 2. 冻结模型与先做的零重算后处理
保留100部件、固定底、30道干接缝、摩擦0.5（研究基准，不作为实测）、36股PT、D50/D40研究候选、现有法兰以及150个广义梁截面。原生0错误10警告不是工程合格。保留现运行20s诊断不干预。提取PT_BALANCE/Gravity/GRAVITY_CHECK末帧：36股S11×140mm²轴力、锚固反力与接缝压力/面积/开口，法兰Mises/PEEQ、能量ALLAE/ALLSD/ALLVD/ALLIE/ALLWK/ETOTAL；预应力名义6.4512MN不是有效长期力。核对各步反力符号、合力和力矩。模态30阶已记录0.15404、0.15457、0.52687、0.57229、0.61679、0.67191…6.0875Hz；按振型和方向参与质量识别整体弯曲，不自动把第3阶当作二阶塔弯曲。有效质量不足按适用规范增加阶数，不能只看30阶数量。

## 3. 阻尼与步长
R57实际材料alpha=0.014523, beta=0.00342442，HRB500缺该卡，MASS/ROTARYI有alpha，梁刚度阻尼需核查。均匀比例公式xi=alpha/(2omega)+beta*omega/2，在0.15404Hz为0.916%、6.0875Hz约6.57%，不是实际整机阻尼。先取1%名义结构阻尼为低耗能对照，2%和5%为敏感性，不声称实测/规范指定；选首阶及识别的高阶塔弯曲有效质量控制频率（不是任取阶次）；等阻尼系数alpha=2xi*w1*w2/(w1+w2), beta=2xi/(w1+w2)。分区材料/质量/刚度贡献核对，实际自由衰减两水平方向分别以小幅静力扰动释放，至少5个周期，40–65s，取峰值对数衰减或带通拟合；无损伤滑移以隔离结构阻尼。气动阻尼单独按运行状态与方向从耦合或扰动试算辨识，不和结构阻尼或接触耗能重复计算。
风短时20s: 保持0.025s，与0.0125s独立比较；地震初始/最大0.005s，与0.0025s对照，最小1e-7s仅收敛下限。完整风荷载0.05s采样、地震0.005s采样不变，不把求解细分当新增信号频率。用塔顶位移、基底弯矩、PT力、法兰应力及接缝开口比较，整体峰值差≤5%、局部≤10%作为预先声明的研究门槛，非规范限值；近零量用归一化绝对差。不够则细化。关键区高频历史，不增加全塔场输出；当前每2s场输出不足取峰。

## 4. 地震输入验证
固定底相对位移方程 M u¨+C u˙+f_int=F_w−MΓa_g。X=东、Y=上、Z=−北；先对单位1m/s²两水平独立施加全质量惯性，核对质量2,798,843kg对应约2.798843MN增量反力和重心力矩，同时对照直接基底加速度方案；验证刚体/点质量、偏置惯量、PT和所有实体的实际覆盖，检查MASS不重复。保持重力。相对位移/加速度与绝对加速度区分。绝不能同时基底加速度和等效惯性力。七组现有记录仅研究用，按嘉鱼项目场址批准地震参数及NB/T11600全文、适用抗震规范重新核对危险性、场地类别、长周期目标谱、谱匹配及是否需竖向分量，不擅定PGA或场地类别。先一组完整原始时程通过，后七组；不得用短截断替代完整结果。

## 5. 风载与正式工况
R57 NTM_PILOT只有20s；前10s平滑启动，故非正式统计。现R55名义参考点六分量与144塔身力为一向外载传递；不使用塔底响应作外载。保持当前结果仅为塔架等效模型。若开展柔性叶片响应与高保真结论，须从OpenFAST真实时变轮毂姿态、位置、方位角、桨距和展向外气动力取得同一时刻坐标，力矩移置、合力/合矩守恒，并选取实际可实现的转动/耦合方法；不得把叶片分布气动力和其等效轮毂合力同时施加，也不得重复施加已由FE计算的重力、惯性和结构反力。无双向反馈时称单向/解耦。
研究矩阵：A 原R57短NTM；B 阻尼/步长/惯性验证；C NTM/ETM 20s短时诊断；D 七组纯地震（先1组）；E 完整额定NTM与ETM风599.95s（按实际源时轴，保留600s量级及多seed统计）；F 原14组W+E仅额定正常/极端湍流敏感性，不能称IEC正式抗震设计。新增运行状态筛选：额定正常发电、额定急停、无风停机/空转、切出风速停机/空转；由OpenFAST生成真实荷载源并按控制响应选择代表性工况。急停不能用ETM替代。风震初始风达到稳定、事件时刻以原始时间轴及稳定性验证为准，30s不是规范指定；同时考察地震方向（例如0/90度及代表斜交作研究筛查）及运行状态，先低成本OpenFAST筛选再FE精算；不盲目扩大长算矩阵。

## 6. 法兰/配筋
原100mm法兰、385mm悬伸、孔面积900mm²而Φ30圆面积706.86mm²（面积差27.3%）；局部孔周强度不可直接定稿。R57整体基准保持Tie，局部建立实体法兰、实际锚垫板/接触、经设计来源核实的螺栓或锚固构造，孔周真实圆形与网格细化对照，输入全塔同一时刻N/M/V/T与PT力；检查板弯曲、承压、孔边应力及塑性。局部验证后才决定整体模型是否改；无施工图不得编造螺栓数量或预紧力。R39 D50/D40研究候选有历史S06条件计算依据，但未完成全部风震N-M-V-T与锚固、保护层、预应力损失设计验算。不能当定版。

放行：R58各分支由Codex在原生CAE中复制操作、导出独立INP、收据和日志；每项有数值和原图。没有最终20s证据、阻尼/惯性/局部连接与场址规范确认之前，正式长时风震HOLD。
