# 原生输入检查

本次两份输入仅在混凝土顶节的288个节点坐标不同。输入生成脚本回代后逐字节校核，三档风的150路时间历程保留原值，原荷载映射文本校验值相同。张拉和重力分析步与原塔、既有脉冲模型均相同。

|项目|原塔|混凝土顶节中段增厚|
|---|---:|---:|
|输入字节数|174 556 834|174 557 434|
|检查耗时 / s|56.97|56.52|
|错误|0|0|
|DAT警告|18|18|
|MSG警告|0|0|
|原生标志|ANALYSIS DATACHECK COMPLETE|ANALYSIS DATACHECK COMPLETE|

两份输入有相同的11条非动力初始条件类提示，与既有作业逐条一致。旋转惯量输出的方向信息提示1条，二维厚度通用提示1条，Tie主次面网格2条及调整节点3条，部分单元应变LE改为E共2条，叶片相关梁单元曲率和扭转方向提示2条。逐项提示原文见回执。Tie离散影响局部应力，保留原输入和[网格影响](../2026-12-31-joint-validation/WALL_MESH.md)的限制。其余7条为各模态动力步速度初值提示，对应各自独立起算的7个动力步。依据[模态动力分析的初始条件](https://docs.software.vt.edu/abaqusv2025/English/SIMACAEANLRefMap/simaanl-c-modaldynamic.htm)，使用 CONTINUE=NO。后续还须查实首帧与独立校核时程。

- 原塔 [输入摘要](A90_input.json) · [检查回执](A90_run_dc.json) · [原生日志副本](A90_run_dc_logs.zip)
- 增厚 [输入摘要](B90_input.json) · [检查回执](B90_run_dc.json) · [原生日志副本](B90_run_dc_logs.zip)
- [输入生成](decks.py) · [调用](run_native.ps1) · [核验](validate.py) · [移除机器、路径及许可标识的日志归档](archive.py)

本记录仅确认原生输入检查。学术判据见[计算前约定](PROTOCOL.md)。