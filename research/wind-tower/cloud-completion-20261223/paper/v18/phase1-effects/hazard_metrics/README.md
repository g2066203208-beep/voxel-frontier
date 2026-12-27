# 第一阶段的地震与风震同窗比较

[正文、公式与四张表](HAZARD_METRICS.md) · [同窗逐案总表](aligned/README.md) · [运行组合点积复核](audit1/operating.csv) · [记录与台站](audit1/events.csv) · [既有成果指纹核验](quality/checked.csv)

本目录仅后处理存档结果。无新求解，无 ODB 访问，无新增风样或地震记录。A100、预压与重力平衡初态、30 阶线性模态体系，单震为研究候选。全程沿用原有峰值及网格定义。多次转向和时移只增加比较条件数。

## 新补的数值证据

1. 逐行核对 63 条双水平输入的时间轴、来源 SHA-256 和调幅同源性。按事件去重，21 对记录分属 14 个事件。新增三种强度对照共 441 个对数割线值，24 方向分拆为方向轴与极性。目标轴峰以原仪器两轴较大值定义，不用点对点水平合峰替换。
2. 运行组合对 105 个完整窗和 105 个共同前缀的组合控制位置，用原始地震输入与单位脉冲核逐点作时域点积。风项采用 FE21 的 W09、W19。W11 由 C11 减历史 E07 的有符号增量恢复，此 E07 只参与恢复风项。内外区以同一基态作张量计算，重构组合控制值和原表差小于 5.01×10⁻¹²（原单位）。全窗峰值的寻峰过程已由上一级 fixed_window.py 复核，本目录单独核其控制点及分解。
3. 停驻 15 条单风、7 条单震的已提取时程按记录实际持续时间同步。每条记录 2 种极性、3 个起震时刻。逐格恢复原 17 指标的单风、相应极性单震与组合峰，同时保留时刻、适用的位置和组合控制时空点的单项值。10,710 个既有峰均复现，最大绝对差 5.01×10⁻⁷ 以内，单位随原指标。另补 2,520 个增量诊断。三处弯矩为 CUT123、CUT125、CUT127 参考截面结果，含原提取的筋力贡献。基底量源于支承反力。上下转角为相邻采样环拟合差。局部 48 个法兰监测点没有覆盖 S01 或 C31 全区应力。
4. 放大平方分解在停驻 11 个向量范数、2 个含初态的等效应力、4 个增量范数上各做 630 次，最大无量纲残差 1.34×10⁻¹⁵。该 17 项与原 17 项的组成有别。单束应力及合力的上、下限 4 项只作按方向定义的放大率比较。对比控制条件时同时列出绝对峰值与相对放大最大值。
5. 删一记录、整风场和整事件保留实际分组。40 m/s 的 3 条风输入只有 2 个风场且第 2 个风场缺正偏航，删去一个种子后设计不对称，仅用来诊断。全部统计以现有格点为限。1%、5% 等阈值仅用于读数稳健性检查。

## 文件与复现

目录结构相对 D:/WT52 保留。使用 Python 3.11 以上版本、NumPy 和 pandas。复现时在原有只读输入目录树下创建同名空白副本目录，仅放 4 个脚本，再执行下列命令。每个标签只能写入新目录。若仅重复质量复核，保持当前结果，改用命令 `python -B quality.py quality_repeat`。脚本默认单线程，按文件读哈希，按风样顺序处理，只保留所需短窗。

```powershell
$env:TEMP = $PWD.Path
$env:TMP = $PWD.Path
$env:MPLCONFIGDIR = $PWD.Path
python -B parked.py aligned
python -B audit.py audit1
python -B quality.py quality
```

- [停驻来源](aligned/sources.csv)有 140 条指纹，文件相对 D:/WT52。22 条时程分别读取 RNA_reference.csv、base_reactions.csv、section_resultants.csv、ring_history.csv、joint_ring_differences.csv 与 extra.npz，并对照既有 pairs22.csv 和 combo_sources.csv 中的指纹。
- [地震和运行来源](audit1/sources.csv)有 88 条指纹。原始输入位于 package/inputs，记录表位于 paper_v18_20261227/scope_revision/condensed，方向及幅值表位于 stage1_20261226。运行组合原表位于 paper_v18_20261227/ch4_revision/window_check。数据均来自现有可追踪工作区。
- [运行统计](audit1/operating_effects.csv)的 first、second 分别表示风样与地震记录。drop 为 none 时使用原完整设计。各总效应含交互，不能相加。cross_sq_pct 对应控制位置的方向交叉项，interaction_pct 对应离散表的非加和离差份额，两者定义不同。
- 停驻指标的 W、E、WE 峰时均从起震时刻起算，叠加 onset_s 后为全局时刻。PT_absolute_dS 表示单束应力增量绝对值的全束全时程峰，PT_absolute_dN_MN 表示 36 束轴力增量先求和再取绝对峰。inner_increment、outer_increment 先取应力增量张量再算等效应力。每个文件中遗漏的指标字段保留空值，未用零替代。
