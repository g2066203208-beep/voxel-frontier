# 第四、第五章配对数据与计算复做

[无量纲分析](DIMENSIONLESS_SENSITIVITY.md)。本目录在论文目录下发布，脚本按原 D 盘研究工作目录关系复做。新建一个与四组数据文件夹同级的空目录，复制本目录脚本与上级 [paired.json](../paired-sensitivity-20261226/paired.json)。以 Python 3、NumPy、pandas、Matplotlib 执行 factor_effects.py、structural_effects.py、effect_figures.py。中文绘图需 Microsoft YaHei 或将字体设为当地中文字体。无需调用 Abaqus。

|同级数据目录|依据与索引|
|---|---|
|stage1_20261226|[原双水平与角度筛选](https://github.com/g2066203208-beep/voxel-frontier/blob/c16e6a6cc4c60af19f6ab3ccf1637ebba69638fb/research/wind-tower/seismic-audit-20261224/native-prep-21-v3/serial-20261226/stage1_20261226/README.md)|
|stage1_synthesis_20261226|[原生风和风震组合选项](https://github.com/g2066203208-beep/voxel-frontier/blob/c16e6a6cc4c60af19f6ab3ccf1637ebba69638fb/research/wind-tower/seismic-audit-20261224/native-prep-21-v3/serial-20261226/stage1_synthesis_20261226/README.md)|
|stage2_identification_20261226|[FE21 核验和初应力对照](https://github.com/g2066203208-beep/voxel-frontier/blob/c16e6a6cc4c60af19f6ab3ccf1637ebba69638fb/research/wind-tower/seismic-audit-20261224/native-prep-21-v3/serial-20261226/stage2_identification_20261226/README.md)|
|stage2_material_20261227|[同几何模型的屈服参数对照](https://github.com/g2066203208-beep/voxel-frontier/blob/53b4e03667656ff11c831187fbe2f73eaf2de467/research/wind-tower/seismic-audit-20261224/native-prep-21-v3/serial-20261226/stage2_material_20261227/README.md)|

[荷载输入及结果表 SHA-256](factor_evidence.json)，[结构输入及结果表 SHA-256](structural_evidence.json)。两者均对应实际读取的 CSV 或 JSON 原字节。若本地跨平台检出修改了换行符，应先恢复未修改的文件再核对。表格条件重合须按风场、地震、方向与入震时刻检查，不能按文件长度相加。

[不重复的正交项](factor_terms.csv)给出 44 组响应在四套试验中的 632 个正交分量。各项单位为响应单位的平方，share_pct 为方差占比。relative_RMS_pct 为每个单独正交项的相对均方根。总效应含已计入的主项和交互，不能跨因素求和。[逐记录条件值](recordwise_effects.csv)在各自时窗内计算，无场地发生概率含义。降采样对加速度峰值的影响另见[时标复核](https://github.com/g2066203208-beep/voxel-frontier/blob/53b4e03667656ff11c831187fbe2f73eaf2de467/research/wind-tower/seismic-audit-20261224/native-prep-21-v3/serial-20261226/mode90_20261227/README.md)。