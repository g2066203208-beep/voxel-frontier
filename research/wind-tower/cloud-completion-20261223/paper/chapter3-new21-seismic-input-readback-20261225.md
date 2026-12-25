# 最新NEW21 v3地震动复核：不是旧EQ05版本
## 最新版本及实际验收
源分支 `research/advisor-highwind-prep-20261215`，提交 `226fcb19465344fc59c317d9628628472450004a`，[2026-12-24新版完成收据](https://github.com/g2066203208-beep/voxel-frontier/blob/226fcb19465344fc59c317d9628628472450004a/research/wind-tower/seismic-audit-20261224/native-prep-21-v3/results/51583382256/completion.json)；Actions 51583382256；真实附件17767700935。
本次独立下载 `R52_NEW21_seismic_126_HOLD.zip`，77330583字节，原包SHA256 521cd4f4c81060dfbd280e81b8dbb0c30f9830843aeeb4cd54fa0a6bbda55f91 完全一致，194个成员。逐一读取21个原始波NPZ并校验SHA256，逐一校验63个Abaqus幅值INC的SHA256；将全部双水平时间序列和原经地理坐标转换的实测波×对应调幅倍率直接比对，逐点最大绝对残差=0 m/s²，PGA复算误差<1e−10m/s²。不是只读回执数字或重新假造波形。[全63组逐案复算证据](chapter3-new21-seismic-input-readback-20261225.json)。

## 强度对照机制
多遇、设防、罕遇各7条实测地震动（21条不同来源记录），**同一类别的6/7/8度始终共用完全相同7条物理记录**。每条记录按原仪器坐标最大水平分量PGA设目标，两水平共用倍率，实际地理X东、Z南幅值保持原双水平关联；Y竖向不输入。每个类别内强度严格单调。

| 地震类别 | 六度/七度/八度仪器PGA目标 m/s² | 七/六同波倍率 | 八/七同波倍率 |
|---|---|---:|---:|
| 多遇 | 0.18 / 0.35 / 0.70 | 1.944444 | 2.000000 |
| 设防 | 0.4903325 / 0.980665 / 1.96133 | 2.000000 | 2.000000 |
| 罕遇 | 1.25 / 2.20 / 4.00 | 1.760000 | 1.818182 |

地理坐标PGA不一定等于仪器目标，例如设防八度X分量实际范围0.93077–2.08450m/s²、Z分量1.69355–1.96133m/s²；这是正交旋转后分量极值可变化，不能据此认为倍数算错。原始和实际地理各方向PGA均留痕。

## 谱匹配与正式求解状态
基于暂定代表性场地和Geng等2008年研究中6s至10s的1/T衰减延拓进行研究筛选，非直接规范或真实风机场址认证。最新九档RotD50在十个实际主要模态周期点的均谱最大误差：多遇4.88/7.52/7.52%，设防11.62/9.08/11.50%，罕遇17.22/18.41/17.59%，全部≤20%。[实际复核表](https://github.com/g2066203208-beep/voxel-frontier/blob/226fcb19465344fc59c317d9628628472450004a/research/wind-tower/seismic-audit-20261224/native-prep-21-v3/results/51583382256/suite_diagnostics.csv)。X/Z各自与同目标的方向诊断同时通过4/9；三罕遇X方向偏差39–40%，不得隐藏，也不能未经专项规范确认当作强制独立淘汰标准。
63组实际输入、126原改候选、screen/fine各126文本校验已完成，14个八度独立INP；正式release、native Data Check、native solve均false（HOLD）。这是限定学术参数研究的可用输入准备，不是结构响应结果。正式结构敏感性需相同模型Abaqus求解及真实提取；旋转方向研究尚未运行。

## 旧EQ05为何不能代表强度变化
旧冻结I7R、I8R七波组是分别按群体谱匹配而成，部分原记录不同；共享EQ05确实同事件3468635、同17000点、同dt 0.005s、同方向，原生INP比例残差2.707e−10，原倍率4.7631355→4.5967556，实际PGA X/Z由8.07794/8.18479→7.79577/7.89889m/s²，两水平同比小3.49%。这不是把不同原波直接比较，也不表示独立群体目标谱拟合必然算法错误；但不能用该旧配对解释同波更强烈地震响应。新版已消除该问题，同一类别共用原七波并统一按目标PGA递增。旧14+2原生结果独立保留，不属于NEW21最新63组。旧版来源：[INP真实比值复核脚本](https://github.com/g2066203208-beep/voxel-frontier/blob/8b2ad79c2c79289cca62d62ad1d5d48a7f73716f/research/wind-tower/cloud-completion-20261223/native-remaining-prep/screen52/I8R/scale_check.py)、[比值结果](https://github.com/g2066203208-beep/voxel-frontier/blob/8b2ad79c2c79289cca62d62ad1d5d48a7f73716f/research/wind-tower/cloud-completion-20261223/native-remaining-prep/screen52/I8R/scale_check.csv)、[旧实际输入清单](../seismic-results/63_input_manifest.csv)。
本次无新增求解，不改变任何实际输入、正式发布状态或现有计算队列。