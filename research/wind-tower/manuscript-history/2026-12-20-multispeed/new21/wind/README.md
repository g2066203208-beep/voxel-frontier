# 两档正常湍流下的风轮与塔身同步荷载

本目录按[风速与地震工况讨论](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-7889867951)追加两档新入流。依据[导师要求 A23、A36、A38](../../../2026-12-19-advisor-scope/v08/ADVISOR_REQUIREMENTS_MASTER.csv)，要检验风速升高后钢混结合部的需求和构造改进效果。15 和 24 m/s 为本研究的选点，不对应指定重现期。

## 对照设计

既有额定以上样本 19.20214 m/s 与额定风速 11.4 m/s 之间缺少可比的中间点。15 m/s 用于核对变桨后的风轮推力与塔身风阻变化。24 m/s 的历史均匀风不能描述湍流，故另取接近 25 m/s 名义切出风速的 24 m/s 正常湍流工况。两档各采用一个随机种子，适于比较特定风场实现下的荷载，不足以推断极值概率。风速瞬时跨过切出阈值不能单独证明机组停机。

- [NTM15.inp](NTM15.inp) 与 [NTM24.inp](NTM24.inp) 相对原有 19.20214 m/s 正常湍流样本只改变 URef。TurbSim 保留 IECKAI、A 类、20261124 种子、161.368806 m 参考高度、51×51 网格和 16 个下延点。[校验值](inputs.json)记录输入及三个程序文件摘要。
- 沿用 [OpenFAST 3.5.3、ROSCO 和机组输入核对流程](../../native.py)。风轮及塔身分别从同一份 BTS 计算。风轮按惯性系六分量绕轮毂读取，在有限元坐标系按 (y,z,x) 取分量，按初始几何移至 (0,160,0) m。塔身风阻沿高积分与 36 段端力配平采用[统一截面和算法](../../tower/tower.py)。[映射程序](../../transfer.py)保留原幅值名和对应的带符号 CLOAD 定义。不得将幅值文件的 D1/D3 名称直接当作全局施力方向。
- 取 100.00～699.95 s 的 12000 个时刻，时间归零后按 0.05 s 间隔输出，前 10 s 平滑加载。NPZ 中 names 为 150 个幅值名，time_s 为时间，values 为 150×12000 数组。前 144 行为塔身端力，末 6 行为参考点力及力矩，单位分别为 N、N·m。仅凭这些外荷载不能判断结合部的局部应力。
- 输出中分别核查风速、转速、叶片桨距角、发电功率及两坐标系力和力矩模长。机组运行状态的判读还需结合控制逻辑。发电功率和转速是诊断量，不用作结构外荷载。

## 可复核的结果范围

[控制样本](control/transfer.json)是已完成 19.20214 m/s 正常湍流的复核。重读其 BTS 和 OUTB，从头积分、移矩并组装后，150×12000 个幅值与原 NPZ 逐值一致，文件 SHA-256 相同。参考点移矩后的最大残差为 5.96×10⁻⁸ N·m。[端力配平](control/tower.json)和[逐通道统计](control/columns.csv)随附。该核验没有重复求解机组。

两档新增计算分别以 native-full-15-NTM 和 native-full-24-NTM 命名。输入文件、启动记录和控制样本均不能替代新结果。各子目录出现经核实的 fast.json、tower.json、transfer.json 后才表示对应风轮、塔身及转荷载环节已通过检查。有限元响应需要另行核对。

## 复现步骤

按[原数据准备流程](../../BASELINE.md)准备 bin、sources、模型基底及塔身几何。塔身原脚本和几何可放在原数据根目录的 analysis/tower/source/tower-drag 或按原流程放在 tower/source/tower-drag。下方命令在独立研究盘上调用，DATA 为已恢复的数据目录，WORK 为新的输出目录，避免与历史结果混用。

```text
python -B run_new_wind.py DATA WORK 15
python -B run_new_wind.py DATA WORK 24
python -B transfer_new_wind.py DATA WORK native-full-15-NTM
python -B transfer_new_wind.py DATA WORK native-full-24-NTM
python -B archive_wind.py WORK native-full-15-NTM native-full-24-NTM
```

也可用 `wind_watch.py DATA WORK` 等待并代替两条转荷载命令，最长七小时。已有原始计算文件时只核对和后处理。归档脚本将完整 BTS、OUTB、轮毂及端力数据、150 条幅值和日志写入 WORK/packages，逐项回读核对 SHA-256，不含第三方程序。
