# 整塔—钢混结合部结果提取与归档要求
2026-12-25；针对158 m现有A100及IR120模型。此为输出与后处理建议，不改变现有求解队列、地震HOLD或材料/连接物理模型。依据实际wind_read.py blob d515acf665e5261fc3b921575b50b2053531c6d9、prepare_output_v2.py blob d05d2132bb82a1f8e7b0bd3e58eb41ee107a9ed8、auditpack.py blob b4bcedd2eb6896caf2a957b4b5bb9239a8394e91 和 archive_gate.py blob d5122eddbd3d24edd52923d1728742e2d0f0c0f3。未重新解压全部Drive包，未运行Abaqus。

## 1 已有数据先复用
- RNA_reference.csv：0.005s水平相对位移与绝对加速度、基底运动；160m RP区别于158m实体塔顶。
- ring_history.csv：72环平均U、绝对A、绕X/Z的拟合弯曲转角及拟合残差；不是每个节点的峰值，也没有独立扭转角。
- section_resultants.csv：143参考截面，solid、PT、sum及总和扰动的有符号三力三矩；实体积分点均值乘实际截面多边形面积与PT穿越力，属于近似截面需求，未证明包括所有普通钢筋或全部传力路径。全局Y竖直：N=Fy，Vx=Fx、Vz=Fz，Mx/Mz为弯矩，My为扭矩。
- base_reactions.csv：两组支承及合计，逐帧初态+增量；核查全部支承、反力矩及参考点，不把惯性存在时不同高度的内力差解释成不平衡。
- region_stress_frames.csv：31混凝土+4钢塔段+1法兰实体共36区域保存帧极值S1、S3、VM、S22与部分E22增量；PT独立表。critical_stress_peaks.csv有控制帧、时刻、单元、IP；法兰内外区仅保存跨帧极值，现提取脚本并不保存两区逐帧曲线。
- PT_stress_frames.csv、extra.npz：36束初始S11、逐帧增量与总轴力；48路六分量原生应力历史（0.05s），应核实历史点身份与应力初态；现NPZ没有完整48点初态六分量和全法兰逐帧张量，不从最大值倒推空间分布。
- joint_ring_differences.csv：结合部相邻环平均位移差/转角差；Tie模型中不称开缝或滑移。
- initial.json仅保存30阶频率、初始PT合力、重力支承反力等，当前dynamic_output没有明确请求GU/GV/GA，不能据频率表完成逐阶响应分解。
- 已归档动力风场间隔0.25s，Nyquist 2Hz，30阶上限约6.10Hz；不用于全30阶动态频谱或连续峰值保证。RNA 0.005s，48点0.05s有独立采样口径。稳态8结构工况没有动力加速度时程。

## 2 后续每个原构造动态工况的补提（先从仍有ODB的新工况原生试验）
保留现提取器及原回执，新建只读补提sidecar，旧结果不覆盖。重力末态和动力控制保存帧，按同一坐标系、instance、element、IP匹配应力张量；S_total=S_Gravity+delta_S；计算主应力/Mises后求峰值，不相加不变量。核对实际分量标签及局部坐标转换。空间表保存case/model/step/frame/time/instance/element/IP/x,y,z/区域/材料/应力六分量Pa/应变（实际存在时）及参考几何积分权重。只保存法兰、C31、S01关键区域的完整积分点空间场，必要时包括C30/S02对照。对所有工况存初态及各主要指标的控制帧；先选时刻再读整组相同帧，不把各自峰值拼为同刻传力。对近奇异点报告网格、路径、高应力区域及权重分位数，不用节点平均掩盖峰值。
- 法兰：全板、实际内外区域，径向/周向/厚度坐标和应力张量；sigma_rr、sigma_theta_theta、sigma_yy、tau_rtheta、tau_ry、tau_thetay由统一圆柱基转换。拟保存内外区逐帧极值及位置、关键帧径向路径/周向/厚度分布，区别弹性弯曲和局部约束；未输出的法兰应变不可补造。
- S01/C31：上下多个实际网格层的周向轴向应力S22、主拉/主压、VM（钢）、剪应力及U/E；内外侧分别取样，保存控制帧全积分点应力；明确混凝土弹性拉应力是需求而非开裂后应力。
- 36束PT：用实际束位角度、初始应力和增量求各束力，绘制同刻周向分布与拉压方向变化；若需普通钢筋应力，先核实现母本是否有独立钢筋单元及实际输出。
- 结合部：同一时间相邻截面六分量、相邻环变形、PT轴力，统一+Y截面法向及力矩参考点；比较相邻截面时考虑中间构件外载、惯性及阻尼。SOF/SOM等原生截面输出只在实际过程支持且原生验证后采用；不以已有近似积分冒充精确截面平衡。

## 3 仅对未提交新作业或后续选定控制作业建议增加输出
不改正在运行的INP。优先将当前30阶模态和同构型归一化振型、模态参与因子/有效质量、必要质量/刚度信息及各模态在目标IP的六分量模态应力保存一次；通过Abaqus/Standard history modal output请求GU、GV、GA，频率1（0.005s），先做小规模原生验证确认可用。存模态编号、归一化、初态及各自模态时程，复算2/4/10/30阶和与原生输出的误差；30阶本身的充分性须独立检验。TA用于绝对加速度，或相同主基底A+a_g；不双计基底。代表工况全场可用已有fine 0.05s，关键高阶响应小范围节点/截面及选定材料点建议0.005～0.01s（仅在原生输出支持下），按收敛及频带验证选取；不能用0.25s差分或插值补回高频峰值。0.05s场也不保证6Hz连续峰值。
建议新归档 joint_point_geometry.csv、joint_initial_tensors.npz、joint_control_frames.npz、joint_zone_history.csv、modal_basis.npz、modal_history.npz、extraction_receipt.json；文件名为计划而非已存在。每工况保存同刻全套局部/整体结果，不扩大所有塔段全时刻全IP张量。先读现有Drive包，按既有ID/SHA去重，不为画图自动重跑已完成作业。

## 4 控制工况非线性验证才增加的变量
在材料与连接模型有依据、网格/初态可比且分析过程支持后：钢材PE/PEEQ、S及LE/E；混凝土CDP的DAMAGET、DAMAGEC、PEEQT、PEEQ、SDEG等（定义相应损伤模型才有物理含义）；实际接触界面CSTRESS/CPRESS、CDISP/COPEN/CSLIP、CSTATUS等（按分析过程请求组变量，Tie不得解释为可开合界面）；必要时荷载—位移、局部刚度、损伤发展/高应力范围、能量平衡。非线性计算独立保留初始及动力发展状态。不能用现有线性模态步输出的应力超限证明真实屈服、裂缝、滑移或破坏。材料改进选择由真实薄弱机制决定，不擅自新增独立接缝/锚固/疲劳专项。

## 5 执行与归档
现有read-only命令：abaqus python wind_read.py <run.odb> <JOB_DIRECTORY> <NEW_OUTPUT_DIRECTORY>。本地D盘。建议下一份未清理ODB先验证补提；在保持现有archive_gate和哈希校验基础上，确认补提文件已完成上传、必要控制原生云图及原生ODB归档后才释放相应ODB。勿修改正在运行的输入、勿删除历史结果。已删除ODB且无相关输出时只能用现存数据；需要补算须另选代表工况并说明原因。校验输入及脚本hash、时间末点、行数/有限值、坐标、标签、同点初态、截面及反力关系、原生结果抽查、字段缺失及采样范围。新补提/新增输出目前均未经本机原生执行验证；本文件不自动启动任务。
官方依据：Abaqus 2025 transient modal dynamics https://docs.software.vt.edu/abaqusv2025/English/SIMACAEANLRefMap/simaanl-c-modaldynamic.htm ; nodal variables https://docs.software.vt.edu/abaqusv2025/English/SIMACAEOUTRefMap/simaout-c-std-nodalvariables.htm ; modal output https://docs.software.vt.edu/abaqusv2025/English/SIMACAEKEYRefMap/simakey-r-modaloutput.htm ; CDP https://docs.software.vt.edu/abaqusv2025/English/SIMACAEMATRefMap/simamat-c-concretedamaged.htm ; integrated output https://docs.software.vt.edu/abaqusv2025/English/SIMACAEMODRefMap/simamod-c-integratedoutputsect.htm ; contact https://docs.software.vt.edu/abaqusv2025/English/SIMACAEOUTRefMap/simaout-c-std-surfacevariables.htm .
