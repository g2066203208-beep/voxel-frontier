# 塔身平均剖面扰动的证据与方法依据

## 1　原始来源

|资料|本次使用范围|可核位置|
|---|---|---|
|导师讨论原话|研究不同风速下结构需求与安全相关响应。风切变的分位数及方法由研究者选择|[导师意见及工作范围](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8116886500)，本地原始转录 21:31～23:32，复核记录 A12|
|ERA5 指数|10 m、100 m 风速均不低于 0.5 m/s 的 180 768 个时次，P25、P50、P75 分别为 0.118、0.199、0.297|[历史主稿表 3-4 与图 3-6 说明](https://github.com/g2066203208-beep/voxel-frontier/blob/c16e6a6cc4c60af19f6ab3ccf1637ebba69638fb/research/wind-tower/cloud-completion-20261223/paper/v17/manuscript-advisor-v31.json#L3753-L3781)。另由本地历史 loads/chapter3.py 读取 P05、P95 为 0.078、0.384。源文件摘要见压缩包 check01/sources.csv|
|塔段外径|原气动积分的 36 段几何，0～158 m。与方案调整后的新几何不混用|[geometry.csv](https://github.com/g2066203208-beep/voxel-frontier/blob/c16e6a6cc4c60af19f6ab3ccf1637ebba69638fb/public/thesis-studio/wind-figures/tower-drag/geometry.csv)，Git 对象 dde5e93b188abefce6d814882d8b39b63c7cedb8|
|原塔身风阻程序|时窗、BTS 解码、竖线节点、地面零速、分段积分、端力与一阶矩守恒|[calculate_tower_drag.py 第 37～110 行](https://github.com/g2066203208-beep/voxel-frontier/blob/c16e6a6cc4c60af19f6ab3ccf1637ebba69638fb/research/wind-tower/cloud-completion-20261223/wind-results/calculate_tower_drag.py#L37-L110)。算法参照，未执行原程序或转用其中其他 BTS 的数值|
|150 路荷载映射|旋转坐标、参考点移矩、启动及塔段端力排序|[independent_historical_audit.py 第 56～79 行](https://github.com/g2066203208-beep/voxel-frontier/blob/c16e6a6cc4c60af19f6ab3ccf1637ebba69638fb/research/wind-tower/cloud-completion-20261223/openfast/iec-expanded/independent_historical_audit.py#L56-L79) 和 [历史核查](https://github.com/g2066203208-beep/voxel-frontier/blob/c16e6a6cc4c60af19f6ab3ccf1637ebba69638fb/research/wind-tower/cloud-completion-20261223/openfast/iec-expanded/historical-independent-audit/51298239550)|
|A100 载荷系数|节点集、自由度、每节点系数、节点数及形心。实际逐项与运行风包 core/mapping.json 比对|[channel_mapping.csv](https://github.com/g2066203208-beep/voxel-frontier/blob/c16e6a6cc4c60af19f6ab3ccf1637ebba69638fb/research/wind-tower/cloud-completion-20261223/abaqus-highwind-preparation/results/51351267642/channel_mapping.csv)，Git 对象 7d9a8a7886efb390fa6ea773323b7d283b4493f7|
|A100 运行风包|9.343881 m/s 的附件 17749603237、19.20214 m/s 的 17749693250。另核对 15、24 m/s 的 17751080341、17750159870|[原流程](https://github.com/g2066203208-beep/voxel-frontier/actions/runs/51543426873) 与 [W98 队列快照](https://github.com/g2066203208-beep/voxel-frontier/blob/4a94f668ced62681055230689acbfc8dcb28ff52/research/wind-tower/cloud-completion-20261223/paper/v18/phase1-wind48-baseline/cases48.csv)。附 [逐文件核对表](inputs_qc.csv)|
|原生特征振型|A100 脉冲分析的 90 阶频率、位移和应力振型，运行对照与 25 m/s 1ETM S06 的前 30 阶作同源复核|压缩包 check01/basis_static.json 记录原作业输入、DAT、MSG、提取数据摘要与符号校正后的误差。对照风作业见 [Issue #52](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8124803444)|

四份纳入的原始 BTS 均使用 51×51 个网格点、16 个近地补充点及 14 000 个时间点。重复高程两套数值相同，保留网格中心点，最终为 66 个不同高程。最低点 1.368805 m。各自 case.inp 中 WindProfileType 和 PLExp 写成 default，实际类型和指数按各自 case.sum 回读为 PL 和 0.200。历史输入为 IEC Kaimal 模型，原始运行汇总中的版本沿用历史设置。没有据软件默认值推断场址实测切变或规范设计参数。

## 2　学术与理论依据

1. Robertson A N, Shaler K, Sethuraman L, Jonkman J. Sensitivity analysis of the effect of wind characteristics and turbine properties on wind turbine loads. *Wind Energy Science*, 2019, 4, 479–513. [DOI 10.5194/wes-4-479-2019](https://wes.copernicus.org/articles/4/479/2019/)。该文针对另一台参考风力机进行多参数筛选，比较不同风速区间、不同输出量及变化范围。其图 5～8 及表 4～5 说明切变影响随考察区间及评价量而变。本研究借鉴分层与控制变量思路，未采用其效应大小或将四份历史样本当作 Morris 全局设计。
2. [TurbSim User's Guide v2，PLExp，式（9）](https://www.nrel.gov/wind/nwtc/assets/downloads/TurbSim/TurbSim_v2.00.pdf#page=31)给出参考高度、平均风速与幂律指数的关系。采用该关系构造两条均值剖面的差。保留既有脉动的操作属于本文的分项扰动选择，不能替代随指数改变而重新生成的完整湍流场。
3. [OpenFAST AeroDyn Theory，Tower Aerodynamics](https://openfast.readthedocs.io/en/dev/source/user/aerodyn/theory.html)给出塔轴法向相对风速和单位长度阻力。原始项目按静止塔身的水平风速计算，塔身运动速度取零，阻力系数与密度沿用已有模型。该分项分析未调用气动弹性耦合求解。
4. Abaqus 2025 [Variables associated with the natural modes of a model](https://docs.software.vt.edu/abaqusv2025/English/SIMACAETHERefMap/simathe-c-modalvars.htm)与 [Theory Guide，Modal dynamic analysis](https://docs.software.vt.edu/abaqusv2025/English/SIMAPDFResources/THEORY.pdf#page=126)给出广义质量、模态载荷和广义坐标的关系。本文以实际 DAT 中的单位广义质量为前提，仅取静态项。按 [Linear dynamic analysis using modal superposition](https://docs.software.vt.edu/abaqusv2025/English/SIMACAETHERefMap/simathe-c-lindynmodal.htm) 所述线性子空间解释其适用范围，不把截断后的局部应力当作未截断的完整静力结果。
5. [Abaqus Natural Frequency Extraction](https://docs.software.vt.edu/abaqusv2025/English/SIMACAEANLRefMap/simaanl-c-freqextraction.htm)说明可请求残余模态。已有 90 阶提取中未另为本次塔身荷载方向计算静态残余修正。因此 30、60、90 阶对照只能量化已保留基底内的变化。

对数割线由两点有限差商定义，合矩峰差的界限来自向量范数的反三角不等式，同刻展开来自模平方恒等式。这里没有由标准规定的“合格灵敏度值”，亦未引入概率权重。