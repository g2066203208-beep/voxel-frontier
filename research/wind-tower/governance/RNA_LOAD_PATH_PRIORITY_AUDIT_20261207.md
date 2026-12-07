# RNA动力参与及气动力传递专项复核（2026-12-07）
状态：优先解决载荷路径，保持V32.2六章目录及原R57输入不变。本次仅核查证据与确定待验证方案，不表示新的RNA模型已计算成功。

## 实际证据
- public/thesis-studio/inp-archive/R57_NATIVE_REPAIR/stages/blade.json：150套B31截面恢复并预检；inertia.json：310个节点惯性特征，轮毂105520 kg、机舱446040 kg；R57原生预压、重力和30阶模态已取得低预压分支证据。
- stages/wind.json：150个有效载荷中144个为塔身风阻载荷，末6个R55_RNA_FX/FY/FZ/MX/MY/MZ均在SET_RNA_RP（装配节点1）自由度1～6施加。叶片展向气动力不直接进入Abaqus叶片单元。不能称RNA完全未参与；也不能称已完成运行态柔性旋转RNA气弹响应。
- R55_FULL_WIND_EQ_DIAGNOSTIC/nominal_transfer_source_audit.json：名义轮毂点到塔顶参考点的六分量力矩移置守恒；不是瞬时转子位置或叶片动态传载验证。
- public/thesis-studio/wind-figures/blade-aero/audit.json：额定11.4 m/s的NTM及1ETM已有各12001时刻、1080个叶片节点通道；两份原始DTU_10MW_RWT.outb均归档。NTM/run_config.json：输出为legacy local Fx Fy Mm Fn Ft Fl Fd VRel Alpha与轮毂六分量；TwrAero=False。应先复用这些源文件，核对节点位置、方位角、姿态、时间及同一风场身份；不能直接将局部坐标下单位展长荷载当有限元节点力。必要时补输出并复算。
- R58_ANALYSIS_PROTOCOL.md：纯震全质量惯性覆盖尚需独立验证。R57低预压与39.7536 MN设计预压分支不可混用。

## 两个可检验路线
A：保留现有150梁RNA，施加一致的叶片分布外部气动力及必要机舱风阻；轮毂转轴、转子方位、桨距及柔性变形通过可验证的关节/运动定义处理。先停机或固定方位静力及短时动力，再运行态。应采用时变力作用点、坐标、梁插值与力矩守恒；替换现有塔顶叶轮纯气动六分量，不能二者同时施加。若采用OpenFAST预计算力，不称双向反馈；驱动/发电机反扭矩须有独立物理归属，不可把整个气动转矩无条件作为机舱反力。验证RNA质量、质心、完整惯量、固定根叶片模态、静力传载、轴承/塔顶六分量、叶尖响应及整塔基底响应；地震用全质量惯性测试确认RNA覆盖。
B：对照既有T046建议的塔顶切口回放：OpenFAST包含RNA重力、惯性和气动耦合的完整接口反力，Abaqus切口下模型不重复保留同一RNA质量及惯性。需核验接口符号、坐标、作用点、运行状态、初始平衡及地震一致性。纯风可先用已有OpenFAST接口通道验证；纯震或联合不能把无震OpenFAST接口时程当作真实受震RNA反力。

优先先用同一额定NTM已归档数据做A与现有R57等效加载对照；若目标仅为塔筒疲劳且A成本过高，B作为有证据的分层方法对照。是否采用A作为正式生产路线，取决于实际算例及用户确认，不更改原模型和论文成果。若需要完整气动-结构双向反馈，应另行建立耦合接口，不宣称现有模型已实现。

## 文献
- Wang等，MSSP (2025), https://www.sciencedirect.com/science/article/abs/pii/S0888327025002845 ：Simpack RNA与Abaqus混塔之间载荷及位移交换。
- Xu等，Renewable Energy (2025), https://www.sciencedirect.com/science/article/pii/S0960148125001375 ：转子/发电机旋转、柔性及塔架动力协同。
- Wang等，MSSP (2025), https://doi.org/10.1016/j.ymssp.2025.113243 ：非线性联合仿真疲劳。
- OpenFAST 3.5.3 AeroDyn坐标与节点输出官方说明：https://openfast.readthedocs.io/en/v3.5.3/source/user/aerodyn/coordsys.html ; https://openfast.readthedocs.io/en/v3.5.3/source/user/aerodyn/appendix.html 。
