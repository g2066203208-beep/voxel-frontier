# 原生RNA转轴验证：Abaqus 2025本机求解门槛

## 当前可交付状态

- 只读源：R57_EQ04.inp，SHA-256 c51650b7ba732546e45d0152399954793ea7962b6b29a08b9edcde844eb1eef5。
- 两份独立输入由 GitHub Actions 49713429380 成功生成，工件 16961081374。
- 原RNA part 的308节点、150套 B31 梁通用截面、155质量、155转动惯量、150条 BEAM MPC 全部保留。
- 仅在独立验证模型中将轮毂侧与机舱侧刚体约束分离，在原轮毂位置新增质量为零的轴承节点与CONN3D2 HINGE；原全塔文件未改。
- 旋转轴以既有5°倾角确定，局部1轴为(0, −sin5°, cos5°)。原轮毂—机舱质心连线与该轴差0.38154°；质量质心线不视为实际轴线定义。
- 两个算例：无重力转轴运动；锁定重力平衡后转轴运动。10 s运动、0.5 s升速、9.6 rpm试验转速。仅验证约束和运动学，不是风机运行时程。
- 采用Abaqus 2025官方 HINGE、CONNECTOR SECTION、CONNECTOR MOTION 和Whole Element Variables定义；运动分量4；历程CUR1/CVR1/CTM1/CRM1。

## 本机下一步（仅用户授权后）

下载 https://github.com/g2066203208-beep/voxel-frontier/actions/runs/49713429380/artifacts/16961081374 到全新独立目录。不得覆盖任何原文件或当前运行任务。

1. 核验两份INP SHA-256：
   - RNA_SHAFT_SPIN_ONLY.inp: 5180614ba1bc6da497de4cfc56ebdfa56f6b2c29ce6adb9371de0db0c229e931
   - RNA_SHAFT_GRAVITY_SPIN.inp: 467df9c720d2560523b3818554c249281f9d8c6250c7155203e8d27abc7419be
2. 确认本机Abaqus版本，逐一进行原生Data Check（2–4 CPU即可），核验全部DAT、MSG、LOG与原始警告；不将退出码单独作为成功证据。
3. 仅无重力算例Data Check通过后运行其10 s独立转轴验证，再运行重力算例。禁止启动全塔、600 s或18组地震求解。
4. 用本目录 inspect_shaft.py 只读检查真实ODB。脚本本身尚未在Abaqus原生环境运行，若API或输出名称不适配，应先列出实际ODB变量并保留修复前后证据。
5. 核对末帧10 s、轮毂/轴承位置闭合、三叶根随相对转角的空间运动、机舱固定、最终转角约9.802 rad、最终角速度1.00531 rad/s。重力算例还需独立核对重力反力与原始总质量乘9.81，输出实际约束反力及能量记录。
6. 任何原生错误、过约束、重力释放异常、角速度或转角不符合时保持HOLD，只修改独立副本。不允许直接移植到原全塔。
7. 保存成功/失败的真实INP、DAT、STA、MSG、LOG、ODB提取及模型截图；回传现有GitHub研究分支。

示例（每个case在不同独立目录中执行，先Data Check）：

    abaqus job=RNA_SHAFT_SPIN_DC input=RNA_SHAFT_SPIN_ONLY.inp datacheck cpus=2 interactive

经原生Data Check审核通过后：

    abaqus job=RNA_SHAFT_SPIN_TEST input=RNA_SHAFT_SPIN_ONLY.inp cpus=2 interactive
    abaqus python inspect_shaft.py RNA_SHAFT_SPIN_TEST.odb --out spin-audit.json

重力算例同理，使用独立job名及路径。

## 后续旋转模型仍需解决的力学边界

已完成22 m/s两种全600 s载荷候选，每组153个叶片结构节点、918条叶片载荷及144条塔身载荷，共1062条幅值。不得直接施加于旧固定构形。旋转验证通过后，还须处理实际初始方位角、角速度与桨距角、预应力/自重初态、控制器与传动链力矩、全塔耦合及实际运动构形与预映射构形一致性。不得同时将预计算气动载荷和预计算全部节点位移强制施加而导致约束反力重复。已有候选载荷不含机舱外表面阻力，不是完整机组气动耦合模型。
