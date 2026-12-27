# 钢混过渡区的实算网格和同窗应力图

复用[原生 A100 三步作业](https://github.com/g2066203208-beep/voxel-frontier/blob/c16e6a6cc4c60af19f6ab3ccf1637ebba69638fb/research/wind-tower/seismic-audit-20261224/native-prep-21-v3/serial-20261226/operating_20261226/README.md)，取 WE_114_D05 步。11.4 m/s 正常湍流加载后 30 s 起震，双水平 D05 是七度设防研究输入。该步按原 30 阶模型给出。两个时刻分别对应 0.25 s 场记录的交界参考截面弯矩增量峰值与 158 m 塔顶环位移峰值。未修改 ODB，未提交求解。

![整体](mesh_model.png)

图 1　整机模型。叶片和机组采用原分析模型的简化构件，图中未补画叶片外形。

|钢混交界局部|过渡法兰|
|---|---|
|![交界](mesh_junction.png)|![法兰](mesh_core.png)|

图 2　实体网格。左图截取 C31、法兰及 S01 交界附近显示。右图为法兰独立显示。

|对象与应力|59.25 s 交界弯矩最大|93.50 s 塔顶环位移最大|
|---|---|---|
|底节钢筒等效应力|![S01弯矩峰时](stress_SSEG_01_237.png)|![S01位移峰时](stress_SSEG_01_374.png)|
|法兰等效应力|![法兰弯矩峰时](stress_FLANGE_SOLID_237.png)|![法兰位移峰时](stress_FLANGE_SOLID_374.png)|
|顶节混凝土最大主应力|![C31弯矩峰时](stress_CSEG_31_237.png)|![C31位移峰时](stress_CSEG_31_374.png)|

图 3　Abaqus/Viewer 2025 输出。每个对象的左右图保持相同的视角与色标，三个对象之间色标不同，单位均为 Pa。以重力平衡末态加模态扰动应力的同点六分量和生成会话临时场，未放大变形。原 ODB 只读，图中变量名的 237 和 374 是帧号。Viewer 外推、结点平均及显示阈值影响着色，图例上下限为方便对照设置，不能读作积分点最大值。积分点极值如下。

|对象|59.25 s / MPa|单元与积分点|93.50 s / MPa|单元与积分点|
|---|---:|---|---:|---|
|S01|131.305|70，3|119.305|62，7|
|全法兰|354.020|4992，8|352.301|5004，8|
|C31|26.157|162，1|24.278|144，1|

每帧对应 768、55,296、384 个积分点。用另存的原生控制帧六分量数组重新求谱值和等效应力，数值与同帧极值表吻合，六处单元和积分点定位全部相符，与 Viewer 应力场标量的最大绝对差约 24.74 Pa，符合浮点精度量级。内区全帧峰值 354.028 MPa 在 60.50 s，该时刻与表中两个时刻不同。表中数据不能用于判断真实开裂、接触或动力塑化。

初次试图直接显示同名临时场时出现空图和重复图，第二次各帧另建场后仍有视图切换警告。均未采用。正式脚本切换时退回未变形几何，在会话内独立选取每帧的变量并固定色标。最终重读回放日志无警告，检查图形区域像素、文件唯一性、峰值及位置。已核对源 INP、ODB、原生控制帧和逐帧表的 SHA-256，ODB 与求解归档相同。

[制图脚本](viewer_fields.py) · [定量复核](viewer_check.py) · [逐图结果](stress_view.json) · [回执摘录](viewer_receipt.txt) · [源文件和图件指纹](viewer_proof.json)。

在原工作目录布置下，将脚本置于与 operating_20261226 同级的独立输出目录。用 `abaqus viewer noGUI=viewer_fields.py` 只读打印，紧接着执行 `python -B viewer_check.py`。依据 [SIMULIA FieldOutput 运算](https://docs.software.vt.edu/abaqusv2025/English/SIMACAECMDRefMap/simacmd-c-odbintroexafieldoppyc.htm)和[会话显示接口](https://docs.software.vt.edu/abaqusv2025/English/SIMACAEKERRefMap/simaker-c-odbdisplaypyc.htm)。