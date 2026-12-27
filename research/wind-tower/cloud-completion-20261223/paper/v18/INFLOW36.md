# 从运行风逐条时程辨别塔底弯矩的均值、波动与极值

**结论。** 同一档风速下，从正常湍流改为极端湍流，18 对同种子样本中，塔底合弯矩峰值和弯矩波动均方根均提高，平均弯矩向量的模均减小。两项竞争使合弯矩总均方根在低风速和额定风速下全部下降，在较高风速下变化很小。因此，不能凭总均方根的降低判断塔底极值也减小。

## 1　模型和时程

沿用[身份审查](https://github.com/g2066203208-beep/voxel-frontier/blob/c16e6a6cc4c60af19f6ab3ccf1637ebba69638fb/research/wind-tower/audit/OPENFAST_36CASE_158M_GAGE_IDENTITY_20261007.md)核定的 158 m 参考整机。以 OpenFAST v3.5.3 已有 36 份原始 OUTB 为源，三档风速、正常与极端两类湍流、每格六个对应种子，统一取 100～700 s，间隔 0.05 s，每份 12,001 个时刻。共读取 432,036 行，保留原始两端点。既有的 9 个塔身量测位置集中于底部 0～2.751 m，本文不以其外推 112 m 处。该批是气动弹性整机结果，不能并入 A100 的局部应力样本数。

读取塔顶偏航轴承 YawBrTDxp、YawBrTDyp 及 YawBrTAxp、YawBrTAyp。分量定义见[同版本 ElastoDyn 源码](https://github.com/OpenFAST/openfast/blob/v3.5.3/modules/elastodyn/src/ElastoDyn.f90#L799-L810)。取各时刻正交分量合量后求峰值，保留峰时。塔底取 TwrBsMxt、TwrBsMyt 除以 1,000 得 MN·m。时间序列为 $\mathbf M_j=(M_{xj},M_{yj})$，长度 $n$。定义

$$M_{\mathrm{pk}}=\max_j\|\mathbf M_j\|,\quad M_0=\left\|\frac1n\sum_j\mathbf M_j\right\|,\quad M'_{\mathrm{rms}}=\left(\frac1n\sum_j\|\mathbf M_j-\overline{\mathbf M}\|^2\right)^{1/2}.$$

$$M_{\mathrm{rms}}^2=\frac1n\sum_j\|\mathbf M_j\|^2=M_0^2+(M'_{\mathrm{rms}})^2.$$

恒等式来自各分量离均差之和为零。$M_0$ 与各时刻合量的平均值有区别。波动项为向量离均差的均方根，保留方向变化，未作带通滤波。先对每条记录分别分解，再计算六条记录的算术平均。表中各列均值之间不能直接代入平方恒等式。

## 2　配对结果

|参考风速（m/s）|湍流|峰值（MN·m）|均值向量模（MN·m）|波动均方根（MN·m）|总均方根（MN·m）|
|---:|---|---:|---:|---:|---:|
|9.344|NTM|271.73|177.43|36.62|181.28|
|9.344|ETM|310.51|167.19|49.14|174.45|
|11.400|NTM|290.48|193.46|34.35|196.50|
|11.400|ETM|322.56|174.31|47.37|180.67|
|19.202|NTM|219.17|108.31|33.26|113.32|
|19.202|ETM|254.73|104.97|43.63|113.70|

表 1　六个种子各自指标的平均值。变化率按未取整值计算。完整[均值和样本标准差](inflow36_groups.csv)与[逐对记录](inflow36_codes.csv)。

11.4 m/s 下，合弯矩峰值均值增加 11.04%，波动均方根增加 37.90%，均值向量模下降 9.90%，总均方根下降 8.06%。波动项平方占总均方的比例在六个种子中平均由 3.08% 升至 6.95%。该风速下低速轴平均推力由 1.364 MN 降至 1.250 MN，叶片 1 平均桨距角由 3.74° 增至 4.53°。这一共变与平均弯矩降低相符。湍流类型、入流实现和控制响应存在关联，不能从该观察中单独识别变桨调节或气动阻尼的贡献。

在 19.202 m/s 时，平均弯矩向量的模下降 3.08%，波动均方根提高 31.17%。总均方根的均值仅提高 0.34%，六对中四对增加。最大单次弯矩 344.013 MN·m 来自 9.344 m/s ETM 第 6 个种子，最大总均方根 202.935 MN·m 来自额定 NTM 第 2 个种子。组平均排序、单一极值和波动排序对应不同问题。

![配对及三因素分解](inflow36.svg)

图 1　左图为同种子 ETM 相对 NTM 的变化，点与线分别代表六对的中位数和极差。右图为 36 格等权主效应，横线表示每次整组删除一个随机种子后的取值范围。横线不是置信区间。

## 3　无量纲效应和解释

按[固定水平分解方法](DIMENSIONLESS_SENSITIVITY.md)，以风速档、湍流模型和种子为三个因素。风速改变时机组工况一并改变。种子编号是配对区组，每格没有独立重复。表中 $S$ 为主效应占响应方差比例，$C_T$ 为计入相应交互作用后的相对均方根，均写成百分数。

|响应|风速 S|湍流 S|种子 S|风速 C_T|湍流 C_T|种子 C_T|
|---|---:|---:|---:|---:|---:|---:|
|塔顶位移峰值|70.60|17.86|5.88|11.69|6.23|4.52|
|塔顶加速度峰值|17.32|50.21|9.77|20.26|25.55|17.94|
|塔底合弯矩峰值|65.23|23.05|6.04|11.12|6.74|4.52|
|均值向量模|94.62|2.43|0.96|22.26|4.25|3.27|
|波动均方根|5.89|64.35|15.20|8.23|14.84|9.89|
|总均方根|96.17|1.21|0.65|20.92|3.24|2.72|

表 2　风速档主要区分平均受力及总均方根，湍流类型更能区分波动与加速度。逐种子剔除后，风速档对塔底峰值的主效应范围为 62.86%～69.62%，湍流对波动均方根的主效应为 61.41%～66.39%。种子与其余因素的交互保留，未当作测量噪声。仅对这些离散工况描述差异，不推断场址风险。风切变指数仍属背景统计，未在本组中作独立扰动。

## 4　复核入口

[时程文件摘要与校验](inflow36_proof.csv) · [逐工况指标与峰时](inflow36_rows.csv) · [主效应、总效应与删除复核](inflow36_effect.csv) · [正交分量](inflow36_terms.csv) · [配对统计](inflow36_matched.csv) · [计算](inflow36.py) · [绘图](inflow_figure.py)

在独立目录放入本节脚本、[方差分解程序](factor_effects.py)、[36 个输入标签](https://github.com/g2066203208-beep/voxel-frontier/blob/c16e6a6cc4c60af19f6ab3ccf1637ebba69638fb/research/wind-tower/cloud-completion-20261223/iec-wind-audit/historical_36_samples.csv)、[合量](https://github.com/g2066203208-beep/voxel-frontier/blob/c16e6a6cc4c60af19f6ab3ccf1637ebba69638fb/research/wind-tower/experiments/T061/openfast_36_resultants.csv)和[基底分量](https://github.com/g2066203208-beep/voxel-frontier/blob/c16e6a6cc4c60af19f6ab3ccf1637ebba69638fb/research/wind-tower/experiments/T061/openfast_36_tower_base_loads.csv)，三项 CSV 须保留原始字节。源 OUTB 可按[历史压缩分件](https://github.com/g2066203208-beep/voxel-frontier/tree/c16e6a6cc4c60af19f6ab3ccf1637ebba69638fb/research/wind-tower/archive/local-assets-20261004-supplement/openfast-36-r2)及已有本地副本逐个核对 SHA-256。本次直接用已存本机的 36 份 OUTB，没有运行 TurbSim 或 OpenFAST。执行命令为 `python -B inflow36.py CASES`，随后执行 `python -B inflow_figure.py`。精确读取采用第 4 型二进制格式，参见[OpenFAST 工具箱](https://github.com/OpenFAST/openfast_toolbox/blob/main/openfast_toolbox/io/fast_output_file.py)。本机另用已存读取器按脚本中指纹复读，295 个非时间通道各帧最大差为零，时间列单独核对。与三份历史表逐份对照 26 项，共 936 项，最大相对差 $4.13\times10^{-16}$。各指标方差分解闭合相对误差不超过 $1.25\times10^{-15}$。这些核查针对读取及统计的一致性，无法替代实测验证。