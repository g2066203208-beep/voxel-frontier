# 复算与证据定位

本研究读取原始模型的方式为Abaqus 2025自带的只读ODB API。新增两项局部试算由本机Abaqus/Standard原生求解器完成。全塔原模型和论文正式正文保留原版本。

## 直接审阅

1. 打开README.md或论文工作室本页。原生30缝面积历史在native_area_traces.csv；odb=0为R57_PT_RETRY，odb=1为R57_IMPACT_A。upper=18表示CSEG_18底面与CSEG_17顶面之间的接缝，其他编号同理。
2. 所有原生接触面场快照与比较在all_native_joints.csv、all_native_original.csv及all_native_rings.npz。提取上段底面的接触对结果，截面坐标单位为m，应力为MPa。时间及阈值在first_crossings.csv，环向压力在pressure_harmonics.csv。
3. section_counterfactual.csv为截面平衡解。joint_benchmark.csv对应四个局部试件的两个网格。直接用Abaqus打开joint48.odb或joint96.odb，查看LOW_PRELOAD和DESIGN_FIXED_DEMAND步的CPRESS、COPEN及CAREA。section_48.inp、section_96.inp可在另一台电脑直接提交；使用Abaqus 2025或兼容版本。对应STA、MSG、DAT已附。
4. wind_validation.csv含36根原生钢绞线的逐根短程核查；local_cases.csv同时列弯矩、同期风/震分量和钢绞线增量。joint_validation.csv中的true_area_fraction表示原生CPRESS>0的节点代表面积比例；真正的全接触对CAREA单列在joint_gap_test.csv和native_area_traces.csv。不得混用两列。
5. admissibility.csv从全矩阵挑各自截面全压余量最小时刻，列出两种预压身份下的偏心比；upper=31的模态传递未通过纯风弯矩方向检验。transfer_wind_validation.csv可核验。模态输出系按无反馈的弹性增量构造的候选传递需求。
6. input_digests.json校验两份整塔ODB及其真正运行的INP，receipt.json核对V2脚本与R56包。计算设计力的数据来自同一提交的T078_PRESTRESS_DESIGN_META.json。全部证据包另附SHA256SUMS.txt。

## 复算顺序

脚本所在目录即输出目录。归档已含原生提取值，不重新提取即可复算截面结果。Python后处理依赖NumPy、SciPy和pandas，绘图另用Matplotlib。

1. 在Abaqus Python下，依次执行extract.py（参数为R57_PT_RETRY.odb）、extract_joint.py（原ODB、IMPACT对照ODB）、area_traces.py（两ODB）、extract_area.py（对照ODB）、ring_pressures.py（对照ODB）、transfer_modes.py（原ODB）、all_joints.py（对照ODB）及all_joints.py（原ODB并指定输出all_native_original.csv）。
2. 用系统Python执行study_local.py、joint_check.py、gap_test.py、transfer_loads.py，各脚本都传入R56_ALL_CASES_DELIVERY.zip和R57_MODAL_SCREEN_V2/results.zip的解压目录。执行harmonics.py和counterfactual.py，无额外参数。执行build_joint_bench.py生成两个局部输入，提交Abaqus作业joint48和joint96，再用Abaqus Python执行extract_bench.py并传入两个已完成的ODB。
3. summary_data.py生成图、阈值、可容许性结果和归档收据；原作者机器上本地整塔ODB路径仅用于校验散列。下载包已附逐文件校验值、局部完整ODB及求解日志。整塔R57原始求解ODB体积较大，此包提供全部用于分析的提取数组而不重复分发原ODB。
