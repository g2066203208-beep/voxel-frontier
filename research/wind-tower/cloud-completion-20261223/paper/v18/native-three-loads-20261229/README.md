# 原塔 A100 在单风、单震与组合工况下的钢混结合部应力峰值

从[已求解的整塔三步模型](https://github.com/g2066203208-beep/voxel-frontier/blob/c16e6a6cc4c60af19f6ab3ccf1637ebba69638fb/research/wind-tower/seismic-audit-20261224/native-prep-21-v3/serial-20261226/operating_20261226/README.md)读取单风 W_114、单震 E_D05 和组合 WE_114_D05。模型使用 100 mm 法兰，厚度方向划分 3 层。OpenFAST 正常湍流风速为 11.4 m/s。组合工况在风加载第 30 s 输入七度设防候选记录 D05 的两个水平分量。单震步内第 63.50 s 对应共同时间轴上的第 93.50 s。未修改模型或重新求解。

## 同部位比较

下表在各自的完整保存时程内取各区积分点最大值。数值链接指向该帧 Abaqus/Viewer 2025 云图。钢塔底节和法兰取等效应力，混凝土顶节取最大主应力。括号为各分析步内时刻。

| 部位 | 单风，MPa（s） | 单震，MPa（s） | 组合，MPa（s） | 组合相对单风 |
|---|---:|---:|---:|---:|
| 钢塔底节 S01 | [131.226](stress_W_SSEG_01_237.png)（59.25） | [62.665](stress_E_SSEG_01_254.png)（63.50） | [131.305](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/cloud-completion-20261223/paper/v18/native/stress_SSEG_01_237.png)（59.25） | +0.060% |
| 过渡法兰全板 | [353.969](stress_W_FLANGE_SOLID_237.png)（59.25） | [325.186](stress_E_FLANGE_SOLID_254.png)（63.50） | [354.028](stress_WE_FLANGE_SOLID_242.png)（60.50） | +0.017% |
| 混凝土顶节 C31 | [26.143](stress_W_CSEG_31_237.png)（59.25） | [14.683](stress_E_CSEG_31_254.png)（63.50） | [26.157](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/cloud-completion-20261223/paper/v18/native/stress_CSEG_31_237.png)（59.25） | +0.056% |

组合下，法兰外区峰值 154.520 MPa 与钢塔底节、混凝土顶节的峰值同在第 59.25 s。法兰全板在第 59.25 s 为 354.020 MPa，较全时程峰值低约 0.008 MPa。对本组输入，三处组合峰值均与单风峰值接近。两者差值不能代替单震时程或推广到其他地震记录。

## 数据与方法

1. [分区极值定位](https://github.com/g2066203208-beep/voxel-frontier/blob/843f5778d23bfb31f731fcc6b416955f8211d0f6/research/wind-tower/cloud-completion-20261223/paper/v18/stage2-joint-frames-20261229/locations.csv)提供峰值所在单元、积分点及共同时间。完整时程共 1 503 帧，单风 541、单震 421、组合 541，常规间隔 0.25 s。对齐时窗另有 1 263 行，每步 421 帧。
2. [出图脚本](viewer_single.py)以只读方式打开 run.odb，在会话临时场中将重力平衡末态的六分量应力与同点模态扰动应力相加，然后计算应力不变量。保持与[组合图](https://github.com/g2066203208-beep/voxel-frontier/blob/f2af7c863793fb13e8ee3afaf2cb0adadd569ee0/research/wind-tower/cloud-completion-20261223/paper/v18/native/README.md)相同的视角、色标和未变形几何。图例单位 Pa，表格单位 MPa。图中外推和节点平均影响着色，表值取积分点。钢塔、法兰和混凝土分别覆盖 768、55 296 和 384 个积分点。混凝土弹性计算中的正主应力只能用于识别受拉区域。
3. [独立核验](check_single_v2.py)复核源 INP、ODB、逐帧表和控制帧数组 SHA-256。逐一用六分量数组计算等效应力或最大主应力，核对完整时程、共同时间窗和峰值位置。七幅新增图的时间、单元和积分点全部吻合，与 Viewer 标量的最大差值为 13.34 Pa 以内。见[核验明细](viewer_proof.json)、[逐图峰值](map_peaks.csv)、[原生输出](stress_view.json)与[回放回执](viewer_receipt.txt)。
4. 原始 Viewer 回放包含 7 项 PRINT_OK、PASS_NATIVE 7 及 RT script done，无 Viewer 警告。首次 Windows PowerShell 启动器将许可证正常领取的标准错误流消息当作包装器错误，未保留独立 Viewer 退出码。原生字段和逐图数值已独立核验。[修正版启动器](run_viewer_v2.ps1)用于后续复现，未重复调用原生输出。

原目录结构下使用空白 D 盘输出目录，旁边保留 operating_20261226、stage2_transfer_20261229、paper_v18_20261227。运行 abaqus viewer noGUI=viewer_single.py，再执行 python -B check_single_v2.py。回放文件 abaqus.rpy 由 Viewer 当次生成，归档仅保留剔除本机路径的回执摘录。
