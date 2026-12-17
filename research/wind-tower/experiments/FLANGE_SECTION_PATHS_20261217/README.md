# 法兰控制区域板厚分析：已完成计算与本机后处理入口

## 已完成的工作，不重复计算

直接使用归档原始INP的法兰和第一钢塔段网格，按Abaqus 2025的线性实体积分点编号计算真实控制点参考位置，建立贯穿100 mm法兰厚度的原积分点路径。未修改模型、材料或连接，未调用求解器。

|控制点|下层—中层—上层单元|积分点参考半径/m|距上表面/mm|距钢壁投影内边/mm|
|---|---|---:|---:|---:|
|风/组合6756-IP6|2148—4452—6756|2.444948|7.044|19.063|
|地震6734-IP5|2126—4430—6734|2.447260|7.044|7.369|
|地震27 s相位6738-IP6|2130—4434—6738|2.444948|7.044|19.063|
|历史疲劳单元6649|2041—4345—6649|不把疲劳节点冒作总应力积分点|—|—|

三个动态控制积分点的垂直投影均在钢塔底壁投影带内、并在法兰底部承压范围内。以上是实际未变形几何关系，不是依单元质心猜测。表5-3质心与新增表5-4积分点为不同位置定义。

生成目录：`research/wind-tower/manuscript-history/2026-12-17-flange-sections/`。

- `section_plan.json`：12个单元、16条线，每线6点，共96个原始积分点；原节点/单元连接、局部坐标及积分权重齐全。
- `integration_point_positions.csv`、`control_point_locations.csv`：实际位置数据。
- `selected_elements.txt`：现有只读脚本可直接使用的12单元参数。
- `receipt.json`：来源及文件哈希。

## 方法依据

1. Abaqus 2025 Three-Dimensional Solid Element Library：C3D8I节点、面、积分点编号。
   https://docs.software.vt.edu/abaqusv2025/English/SIMACAEELMRefMap/simaelm-r-3delem.htm
2. 官方积分点编号图（注意3号积分点靠近4号节点，不按节点3号误配）。
   https://docs.software.vt.edu/abaqusv2025/English/SIMA3DXRefImages/e3dsolid-int-pts-nls.png
3. Abaqus 2025 Computing the Stress Components，Three-dimensional structures：膜分量为厚度平均，线性弯曲分量由应力一阶矩取得。
   https://docs.software.vt.edu/abaqusv2025/English/SIMACAETHERefMap/simathe-c-stresslinear.htm

径向、环向、竖向构成右手基底。先把同点六分量转换到一致基底，再积分；不平均Mises，也不相加不同位置的Mises峰值。板厚采用每层两个原始Gauss点，保持截面合力及一阶矩。径向/环向/面内剪切用于膜力和板弯曲对照；竖向正应力、横向剪切、已有PEEQ另行报告。方法服务于受力机理，不自动赋予压力容器规范中的应力类别或许用值。

## Codex现在只需读已有结果，不新建作业

先查是否已有完整积分点CSV；有则直接使用。没有时，读取既有风、地震及风震组合ODB，各自使用其实际平衡步和动力步，不重跑600 s。

在保持仓库目录结构的本机副本中：

```powershell
# 第一次只列出实际步骤、字段和模型身份。
abaqus python research/wind-tower/experiments/FLANGE_SECTION_PATHS_20261217/read_existing_sections.py "已有结果.odb" --out "新的清单目录"

# 以下步名由实际ODB清单确认；线性扰动才使用perturbation。
abaqus python research/wind-tower/experiments/FLANGE_SECTION_PATHS_20261217/read_existing_sections.py "已有结果.odb" --out "新的提取目录" --mode perturbation --base-step "实际基态步" --dynamic-step "实际动力步" --stress-unit Pa
```

若实际动力步已存非线性总应力，使用`--mode total`，不再把基态叠加一次。原有读取程序保持不变；新入口仅核对12个单元的真实连通和参考坐标，并把选定单元扩展到完整厚度列，再调用原程序和CSV处理器。

导出文件保留：
- 全法兰每帧总应力最大值、材料点位置及峰值时刻；
- 12个单元的原始/基态/总应力六分量历史；
- 已存PEEQ及状态变量可用情况；
- 16条厚度路径的膜、线性弯曲和剩余分量，截面力/矩及组合张量等效应力；
- 源ODB、所用程序、输出文件哈希。

若已经有兼容CSV，可在普通Python直接执行：

```powershell
python research/wind-tower/experiments/FLANGE_SECTION_PATHS_20261217/flange_section_postprocess.py --plan research/wind-tower/manuscript-history/2026-12-17-flange-sections/section_plan.json --history "已有selected_point_history.csv" --out "新的板厚分析目录"
```

本机Abaqus接口未在GitHub runner执行。数学与CSV测试使用明确标记的合成数据，未将测试数据写入论文结果。接口遇到版本差异，Codex只修读取兼容并保留实际日志。不得仅因缺少某个历史输出就重算；按实际字段说明并由总体研究路线决定是否需要补算。

回传到现有研究分支并在Issue #52给出提交、路径及文件哈希。优先提交实际CSV/JSON；ODB沿现有归档方式保留。用户不承担中转。

## 论文落点

本轮新增5.3.3、表5-4及公式(5-6)/(5-7)，写入真实积分点位置、路径及方法，不虚构膜/弯曲结果。收到实际应力后，由ChatGPT直接形成板厚分量对比及机制解释；结构改进参数由Codex总体路线结合实际局部受力决定。
