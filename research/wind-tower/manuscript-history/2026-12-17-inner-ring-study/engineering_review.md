# 第五章内环构造对照审查

结论适用于5.3的R4需求筛查。建议IR120进入锚固圈详查。控制点转移、外缘应力上升及弹性混凝土拉应力均不支持直接签发设计。厚板整体加工为供货假设，未见材质单。钢材为单点屈服理想弹塑性。几何与毛坯屈服同时改变，差异属于组合方案效应。Tie界面传递拉力，混凝土顶节主拉应力需结合该假设解读。20 s NTM试算的外缘PEEQ增长不能移植到EQ04。

## 证据和范围

- 原始R4内侧补读见peak_columns_f32和inner_column_analysis_v3。每例16个节点，单精度坐标一致。表5-10对应EQ04_native下三个projection.csv的frame=28、track=2。外缘与相邻构件取response.csv的frame=28。钢塔为SSEG_01-1，混凝土为CSEG_31-1，均为实例全部积分点的空间极值。各列取极值的材料点可不同。-1为Gravity。全法兰基准峰值沿用PR #58，未重扫旧时程。两份新计算取81个保存帧。控制点的厚度位置随构造移动。PT表的N_kN为S11乘1120 mm²换算，张力和未投影。均为SI模型，应力表单位MPa，PEEQ无量纲。
- 原始配对输入取自Release资产888541812内decks/EQ04/R57_EQ04.inp。B100、B120、B140的probe.inp保留前三个静力步，随后接同向体力静力步。B100与B120分别在预压约0.394和0.411附近反复回退并出现负特征值，人工终止。B140仅完成数据检查。原生MSG记录顶节残差集中，不能单凭该现象归因为接触或材料失效。CDP支线未得到平衡态或动力结果，不作为本文对照。两次停止前中间帧顶节已出现DAMAGET，法兰PEEQ为零。原件未更改。
- transfer_r4.py以现有R4_EQ04_ONLY.inp为母本，校验原件指纹及共用局部部件和方程。正式配对输入为985.951 MPa、CDP及几何非线性。R4采用1280 MPa、弹性混凝土与小变形。二者结果不交叉计算改善率。R4两组分别6线程，Abaqus 2025。DAT中的模态能量与重启动不支持、LE替代、Tie网格和梁曲率等警告保留。未以模态扰动推演塑性。钢和混凝土的全局张量先叠加再取不变量。
- 额外准静力比较使用static_r4.py，S100/S120/S140分别4线程，初态与对应动力模型独立建立，重力后张力和逐组核对。附加体力按EQ04的28 s输入向量施加，仅为统一加载路径的塑性检验。static_result/increment.csv中p_gravity、p_static、p_increment分别为6734/IP7重力值、末值及差，p_outer_max_inc为外缘逐点作差后取最大值。绝不能当作地震全程增量。
- 复算脚本位于research/wind-tower/experiments/FLANGE_INNER_RING_20261217。工作目录内baseline_source、prepared_candidates、native按归档路径放置。提取命令为 abaqus python extract_r4.py 原始R4_EQ04_ONLY.odb 100 120 140 与 abaqus python extract_static.py，脚本使用仓库相对位置。运行包以原生INP及收据为准。静力检验只对三个独立副本实施。未新跑600 s或批量风震。
- 大文件为草稿Release 484239687，见release_assets.json与release_readback.txt。本地分段下载不稳定，首次只读工作流访问草稿返回403。改用已有交接工作流的草稿访问权限，50049883479从GitHub完整下载四个包，核对字节数、各ZIP SHA256、CRC及60项成员SHA256。仅下载和校验，未发布草稿。四个包包括输入、求解ODB和诊断日志。
