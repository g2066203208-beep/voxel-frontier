# 运行风历史结果的适用范围

核对[线上主稿 V31-R52-17-T1](https://github.com/g2066203208-beep/voxel-frontier/blob/0c6434b65d96dd57574fc41aa68f5354d8c2486e/research/wind-tower/cloud-completion-20261223/paper/v17/manuscript-advisor-v31.json)，文件标识 4f22b5c82ebc56c8d1e439cd5d87e8c054e5c6e5。附表为主稿已报告数值，按模型及时间窗分别列示。历史稿为待复核版本。未新增求解。

## 风速与湍流

[OpenFAST 整机统计](hist_openfast.csv)对应[表3-9](https://github.com/g2066203208-beep/voxel-frontier/blob/0c6434b65d96dd57574fc41aa68f5354d8c2486e/research/wind-tower/cloud-completion-20261223/paper/v17/manuscript-advisor-v31.json#L5249-L5308)。每档风速两种湍流各六个随机实现，对每条记录的同步合量取峰后等权统计。9.344、11.400、19.202 m/s 下，ETM 相对 NTM 的塔顶位移峰值均值分别增大 13.40%、8.71%、15.11%，塔底合弯矩峰值均值增大 14.27%、11.04%、16.23%。以 11.4 m/s 组的塔底峰值均值为最高，单次最高值 344.01 MN·m 却来自 9.344 m/s ETM。该批[未保存完整风轮六分量和塔身分布力](https://github.com/g2066203208-beep/voxel-frontier/blob/0c6434b65d96dd57574fc41aa68f5354d8c2486e/research/wind-tower/cloud-completion-20261223/paper/v17/manuscript-advisor-v31.json#L8236-L8248)，不计作 A100 有限元响应。表中增幅沿用原稿，四舍五入后的均值反算可能有微差。

[BF8 降阶模型](hist_bf8.csv)采用[30 阶、1% 阻尼、0～599.950 s](https://github.com/g2066203208-beep/voxel-frontier/blob/0c6434b65d96dd57574fc41aa68f5354d8c2486e/research/wind-tower/cloud-completion-20261223/paper/v17/manuscript-advisor-v31.json#L6487)，各风况仅一条。两类湍流中均为 11.4 m/s 位移最大、19.202 m/s 加速度最大。额定风下 1ETM 相比 NTM 的位移与加速度峰值分别提高 8.40% 和 64.40%。[这些结果](https://github.com/g2066203208-beep/voxel-frontier/blob/0c6434b65d96dd57574fc41aa68f5354d8c2486e/research/wind-tower/cloud-completion-20261223/paper/v17/manuscript-advisor-v31.json#L8663-L8674)仅在该降阶模型内比较。历史 22 m/s 同种子对照另见[整机输出](https://github.com/g2066203208-beep/voxel-frontier/blob/0c6434b65d96dd57574fc41aa68f5354d8c2486e/research/wind-tower/cloud-completion-20261223/paper/v17/manuscript-advisor-v31.json#L7225)，My 分量标准差增加 27.57%，不能解释为合弯矩峰值等比例增加。

## 五档 NTM 的原构造整塔对照

[表4-17](https://github.com/g2066203208-beep/voxel-frontier/blob/0c6434b65d96dd57574fc41aa68f5354d8c2486e/research/wind-tower/cloud-completion-20261223/paper/v17/manuscript-advisor-v31.json#L10240-L10437)和[表5-14](https://github.com/g2066203208-beep/voxel-frontier/blob/0c6434b65d96dd57574fc41aa68f5354d8c2486e/research/wind-tower/cloud-completion-20261223/paper/v17/manuscript-advisor-v31.json#L12543-L12685)按工况、风速核对后合并为[原构造历史表](hist_r4.csv)。五档采用同一随机种子各自生成入流，取风加载后 30～278.995 s，位移与绝对加速度为 160 m 参考点 0.005 s 序列，截面及全法兰应力为整秒及末帧共 250 帧。11.4 m/s 单风由已有分量分离，其余单风与五档组合为独立模态步。24 m/s [控制器未启用停机程序](https://github.com/g2066203208-beep/voxel-frontier/blob/0c6434b65d96dd57574fc41aa68f5354d8c2486e/research/wind-tower/cloud-completion-20261223/paper/v17/manuscript-advisor-v31.json#L6708)，只代表持续发电。10 m/s 不在本组。

- 单风下，11.4 m/s 的位移 2.0907 m、混凝土侧弯矩 79.791 MN·m 和法兰全区峰值 352.559 MPa 均为组内最大。24 m/s 的绝对加速度最高，为 1.2861 m/s²。
- 与历史 EQ07 同窗组合时，9.344 m/s 的位移 2.6214 m、混凝土侧弯矩 96.188 MN·m 和法兰 364.089 MPa 最高。24 m/s 的绝对加速度最高，为 2.1395 m/s²。9.344 m/s 的法兰和混凝土侧弯矩分别在 126、131 s 达峰。总等效应力含平衡态，截面合弯矩亦包含初始弯矩。

在 FE21/A/post 的 W09、W19、C09、C19 原生提取中，复查上述四条的参考点位移及全法兰整秒场峰值，均与正文显示精度一致。其余数值按稿引用。新 A100 的 D05 比较窗仅 30～134.995 s，记录、水准、场输出间隔和弯矩定义均有差异。两组不能共用峰值分母。只有在核对同一模型、同一通道与同一时间窗后才能复用对应的有符号时程。[早期动力步含附加重力的额定风与 EQ04 配对](https://github.com/g2066203208-beep/voxel-frontier/blob/0c6434b65d96dd57574fc41aa68f5354d8c2486e/research/wind-tower/cloud-completion-20261223/paper/v17/manuscript-advisor-v31.json#L7918)不得作为当期基准。

## 风切变

[图3-6、表3-4](https://github.com/g2066203208-beep/voxel-frontier/blob/0c6434b65d96dd57574fc41aa68f5354d8c2486e/research/wind-tower/cloud-completion-20261223/paper/v17/manuscript-advisor-v31.json#L3753-L3807)报告 ERA5 有效样本 180,768 个，风切变指数的 25%、50%、75% 分位数为 0.118、0.199、0.297。[图3-13](https://github.com/g2066203208-beep/voxel-frontier/blob/0c6434b65d96dd57574fc41aa68f5354d8c2486e/research/wind-tower/cloud-completion-20261223/paper/v17/manuscript-advisor-v31.json#L4329)的 0.2 幂律曲线为剖面参考。上述材料支持说明输入参数及风速沿高程变化。未核到其余条件不变、单独改变风切变指数的 A100 结构响应对照，不能给出切变指数的独立响应灵敏度。
