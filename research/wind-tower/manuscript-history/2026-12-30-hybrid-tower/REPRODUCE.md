# 数值复核说明

## 本地复算

在含 replay.py 的目录内执行。测试环境为 CPython 3.12.14、Linux、双精度计算。程序只用本地文件。Windows 可在安装依赖后用相同命令运行。在机器资源有限时把 workers 改为 1。

```bash
python -m pip install -r requirements.txt
python -B replay.py --workers 3 --result-dir replayed --check
```

本次运行通过36项单元测试，并核验逐组时段数、跨组分配、未测点上界、校准选择及周向配对。逐个表格按行列比较，数值容差为相对 1×10⁻⁷、绝对 5×10⁻⁹。不得将 results 设为复算目录。发布的压缩系数文件可以重算 58 张表，核对过程不需要访问原始地震动。独立核查脚本不调用求选帧的函数。统计对比均以同一时程的原始存档为准，未接入任何在线模型。

## 输入和数据约定

- moments.npz 含 15 组风和 7 组震的两个水平弯矩增量分量，单位 MN·m。第二维依次对应 123、125 和 127 号截面。风序列以 30 s 为起点，震序列以 0 s 为起点，步距 0.25 s。使用对应的七度罕遇线性增量除以 0.55 还原八度量级，已和八度独立导出值逐项对照，差值见 source_check.csv。正反向分别取双水平分量的原值和相反数。标签 W50S03P_R06_000_50 指 50 m/s、风样 3、正偏航、R06、原极性、50 s 起震。40 m/s 档中仅 S01 正负和 S02 负有完整分量进入本试验。
- D05_D07.csv 为运行风下两个例子的 360 个对齐时刻。W、E 和 WE 分别为单风、单震和直接组合的弯矩增量。D05 与 D07 属于七度设防候选组。R01 至 R07 是另一批罕遇候选，旧版 EQ05 又是另外一条输入。
- stress_coarse.npz 与 stress_frontier.npz 只保留可能满足 1% 容差的局部应力平方曲线和对照组所需的其余曲线。每个通道内按各自端点最大幅值平方归一化，区间变量为 (r−0.3125)/0.6875。frontier 中每行依次为段号、细帧号×48 加点序号、常数项、一次项和二次项。附加 info 数组列出原幅值尺度、剔除曲线的最大归一化差及原曲线数。各区内按点和时间取最大值，禁止把各分量的单独最大值组合。压缩包独立检验只覆盖保留的系数。原始全量比对的下界及上界详见 results/verified_mixed_raw.csv。
- sections9216.npz 对应六层实体，每条线 12 个积分点。legacy_sections.npz 对应旧版三层实体，每条线 6 个积分点。前两层状态依次是预张拉平衡和重力平衡，后续各状态为重力平衡加相应的动力增量。每条线末维依次为环向膜应力、单位宽度环向板弯矩、上表面弯曲应力、该线等效应力最大值，单位 MPa、kN·m/m、MPa、MPa。角度从水平 X 轴指向 Z 轴，竖向为 Y。截线编号从零开始，原构造的投影面积作为权重。
- line5018.csv 和 moment_driver.csv 是相同荷载下的时间检验。前者为局部六层模型的固定截线，后者为原塔三层网格的同步双向弯矩。后者的试验单独评价，不能当作全板投影的 421 次复核。分区 R1 至 R4 依次为恒厚加厚区、过渡斜面、内侧未改区、外区。历史 IR120 也沿用上述径向界限以便对比，不表示其斜面几何与本次试件相同。
- site_support.npz 给出各时刻的全板最大值和 48 点最大值，时间单位 s，应力单位 MPa。endpoint.npz 用于两端极值限定的全板问题，包含各帧的端点极值、监测点的应力平方多项式。fieldspot.npz 为全场校核的上包络系数。单震的全场快照为既有存档，与按误差目标所求时刻并不一致。全板指标是所有积分点等效应力中的最大值。
- three_coordinates.npz 含三层试算的两种二维坐标，C是一个600帧的校准窗，V排序为12 000、12 000、1 700帧的三个工况。仅存原塔的投影，公开包可单独复核跨荷载的时刻选择。全量模式从原塔应力重算坐标，并逐行核对后，再检验改型误差。索引从0计，如411为20.55 s。
- tower_sections.csv 为179个节点环层的断面数据。按36个构件各自保留首末两层，形成143段。height_sums.npz 每条时程的首列为时间（秒），其余列逐对存放X、Z两个分量。依次为塔顶位移、法兰合弯矩增量、C01–30至S02–04的五组转角贡献、段间环差、段内余项、基底、两种等效截面算得的位移、塔顶切向量及弯矩积分估计的切向量。位移单位m，弯矩单位MN·m，切向量无量纲。
- 驱动程序不调用结构求解软件。研究对象、输出时刻、平衡状态或单位如有改变，应重新做数据校准。未存储时段没有补零或插值。若两输入在全域几乎完全相消，使用相对漏峰率前必须核定分母。

## 复核范围

[结果目录](results/)共71张CSV表。仅凭本目录输入可重算其中58张。全量模式另重算 verified_mixed_raw、timing_detail、tensor_transfer、tensor_traces、calibration_three、pilot_three_scores、pilot_three_basis、pilot_three_series、excluded_load、residual_terms。其余3张使用独立的原始来源，见下文。两种模式均逐表比对，运行时不启动有限元求解程序。

## 全量复核和附加检验

持有补充响应数值的研究者可以将 response_005.npz 和 monitor_transfer.npz 置于同一目录，例如 supplement。二者只包含数值后处理所需的结构响应及其索引。此步从未经曲线筛选的 48 点时程重新提取系数并检查被舍弃部分，同时复算时间误差和旧版监测点的张量对照。另放入 fieldspot_full.npz 可用每帧完整的 55 296 条曲线复核精简后的全板极值。另放入 height_response.npz 后，从每条时程的72个计算端环和143个截面重建各项并逐帧核对。后两份可选文件增加原始数值核查深度，不增加表数。全量模式可重算 68 张表。

```bash
python -B replay.py --workers 3 --result-dir replayed-full --full supplement --check
```

direct_check.csv 和 direct_peaks.csv 为两组独立存档对照，需原有各自的组合输出。spectra_open.csv 以 7 条既有输入、10 个指定周期、5% 阻尼对比时域解和 pyRotd 0.6.1，谱值为 m/s²。持有原输入时，按 src/spectra_open.py 的文件名与列名存放，经 requirements-spectra.txt 另装依赖，再以 --folder 指向该目录执行该脚本。上述 3 张外部对照表不计入默认复算。公开包不附加地震动、求解档案或第三方论文原件。

## 动力校准对照

每份 pilot_*.npz 均含改型算例自己的重力平衡应力和由预压至重力增量提取的局部柱坐标一阶模板，单位 MPa。theta 为弧度，ip 为单元号与积分点号。ds 为原坐标系下规则的 0.05 s 动力应力增量，单位 Pa，分量次序 11、22、33、12、13、23。三层对照从补充包的 monitor_transfer.npz 读取。各组的静力模板均按自身网格生成。

pilot_*_scores.csv 的 point_MAE 按时刻及点平均，peak_series_MAE 先求各时刻分区峰值再平均其绝对误差，selection_pct 在估计的峰时和峰位读取真值，再以真实峰值为分母。basis 表 frame_a、frame_b 从零开始，gauge 是允许任意多帧组合的下界。三层的 extreme_index 和 worst_index 在第 1 号 +8°、第 2 号 −8°、EQ05 顺序拼接的全时程上定位，六层从 30 s 开始。series 表每十步列出一个绘图点，计算统计量使用全部时刻。整条时程留出试验另见 [TRANSFER_TEST.md](TRANSFER_TEST.md)。公开的 excluded_coordinates.npz 提供原塔坐标。独立程序按每次留出、坐标和选帧规则重新比较全部非奇异组合，核验24项选择。改型应力误差和残差分项的逐样本复算需补充响应。

## 结果索引

|研究环节|程序|输出|
|---|---|---|
|份额与控制帧|study.py、envelope.py|operating、scenarios、arcs、sampling、witnesses|
|等预算与简化对照|sensitivity.py|robustness|
|连续域独立核查|verify_certificate.py|verification|
|粗细间隔共用时段|coarse.py、mixed.py、joint_channels.py|joint、mixed_blocks、mixed_witness|
|多间隔独立核查|verify_mixed.py|verified_mixed、verified_mixed_raw|
|空间遗漏和全板误差上限|spatial.py、verify_spatial.py|site_support、whole_plate、whole_plate_witness、whole_plate_verification|
|已存全场的逐帧核对|fieldspot.py|fieldspot、fieldspot_proof|
|最小改动与误差正交分解|secant.py|secant_error|
|板厚、预压和动力重分配|plate_study.py|line_terms、plate_margin、spatial_measures、uniform_lines|
|周向模板与角度划分|circumference.py|cyclic_scores、cyclic_quality、cyclic_locations|
|备选驱动与跨记录检验|line_driver.py、transfer_check.py|driven_line_scores、field_transfer、transfer_details|
|旧版张量估计|stress_operator.py|tensor_transfer、tensor_traces|
|两帧校准与多帧下界|pilot.py、design.py|pilot_six 与 pilot_three 的 scores、basis、series|
|方向覆盖和固定校准帧下的补读|halfcycle.py、calibration.py|calibration_counts、calibration_edges、calibration_locked、calibration_six、calibration_three|
|三截面跨工况分配及上下界|allocation.py、verify_allocation.py|allocation_cases、allocation_frontiers、allocation_summary、allocation_witnesses、allocation_verified|
|按整条荷载留出及张量误差分解|transfer_test.py、check_exclusion.py|excluded_load、excluded_verified、residual_terms|
|全高位移的分段估计与恒等式核查|kinematics.py|height_static、height_diagnostic、height_shares|
|主表汇总|build_tables.py|selection_summary、method_summary、structure_summary|

表内方位、时刻和频率按原始精度计算。录入正文时再按有效数字取舍。文件校验用 SHA-256，Git 对象标识另行记录，两者不混用。
