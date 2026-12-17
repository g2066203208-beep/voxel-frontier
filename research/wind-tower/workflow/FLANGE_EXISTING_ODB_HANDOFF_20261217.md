# 第5.3节现有ODB只读提取交接

## 本轮已经完成，不需重做

- 从正式基准INP直接读取法兰实体、材料及控制单元坐标：10368节点、6912个C3D8I；原生材料`Q355_FLANGE_PLATE_T100`，E=206 GPa、ν=0.3、ρ=7850 kg/m³，Plastic首点315 MPa。
- 从既有单独风后处理记录恢复315.000 MPa静态峰值、342.205 MPa静动力总应力峰值及600 s/601帧定义。27.205 MPa和8.64%只表示区域包络变化。
- 区分三个位置概念：动态扰动峰值单元、总应力峰值点、疲劳热点。6649/10105属于历史疲劳热点，不能擅称总应力峰值点。动态风/组合控制6756/IP6、纯震6734/IP5、27 s相位6738/IP6。
- 5.3节增加材料/总应力表和控制位置表，方法与结果集中表达，不增加重复原生求解。

## 现在需要Codex的唯一动作

读取已经存在的法兰结果ODB，先恢复旧总应力重建程序及原始数据；如能够直接复用，优先复用。若无完整现成CSV，使用同目录`extract_existing_flange_total_20261217.py`只读提取。

### 1. 定位现有文件

沿历史`DYN_NTM_PILOT`、`EQ04`和`NTM+EQ04`的实际ODB/导出路径查找，不使用新RNA隔离ODB代替。记录模型/Job/步骤名称、原始INP路径、文件SHA256。先运行清单模式得到实际步骤和输出变量；不要猜步骤名。

```
abaqus python extract_existing_flange_total_20261217.py "实际已有.odb" --out "全新清单目录"
```

### 2. 恢复同点总应力

只有当实际动态步为线性扰动/模态响应时，选择该模型真实基态步，使用`--mode perturbation`。示例中的步名必须以清单实值替换：

```
abaqus python extract_existing_flange_total_20261217.py "实际已有.odb" --out "全新结果目录" --mode perturbation --base-step "实际静力平衡步" --dynamic-step "实际动力步" --stress-unit Pa
```

如果读取的是实际非线性动力总应力，使用`--mode total`，不再与基态相加。源模型若用MPa单位，显式选择`--stress-unit MPa`，不可凭数值大小猜单位。

程序对同一实例/单元/积分点/截面点的S六分量组合，在原积分点位置计算Mises和主应力；每帧搜索全法兰极值，并输出6649、6756、6734、6738的全部实际积分点时程。原始应力基底不同的情况需先明确坐标转换。已有PEEQ单独导出，缺少的变量照实记录，不填零。

### 3. 需返回的实际数据

- `inventory.json`：实际ODB/步骤/变量/文件哈希。
- `frame_extrema.csv`：基态、扰动与总应力按实际场帧的峰值、控制单元及积分点。
- `selected_point_history.csv`：选定四单元的基态、原始动态、重建总应力六分量和主应力。
- `existing_peeq.csv`及`state_variable_availability.csv`：现有塑性与变量覆盖，不以模态重建推断塑性演化。
- `receipt.json`：模式、单位、文件哈希和实际结果。
- 对单独风342.205 MPa对应的实际材料点及出现时刻给出明确记录；如当前同名模型不是当时模型，记录身份差异，不混用。

### 4. 处理边界

此任务不启动Data Check、不新建作业、不重新求解600 s、不改当前CAE/INP、不覆盖原ODB。脚本数学部分单独测试；Abaqus API在本机按实际版本运行，如有字段或输出接口差异，只修复读取代码并留痕。

完成后将小型CSV/JSON和使用脚本提交现有研究分支，大型原件沿既有GitHub归档方式保存；在Issue #52直接回复提交SHA、路径及实际结论。用户不承担中转。总体模型和下一步是否需要局部非线性复算，仍由Codex依据本轮实际提取结果和总体路线确定。

## 方法依据

- SIMULIA Abaqus 2025，General and Perturbation Procedures：线性扰动响应相对于前序通用分析基态。
  https://docs.software.vt.edu/abaqusv2025/English/SIMACAEANLRefMap/simaanl-c-linearnonlinear.htm
- SIMULIA Abaqus 2025，Conventions / Stress Invariants：先重建应力张量，再由偏应力计算Mises等效应力。
  https://docs.software.vt.edu/abaqusv2025/English/SIMACAEMODRefMap/simamod-c-conventions.htm

本表完成的是现有结果提取交接，不是一份新增整塔计算计划。
