# 从输入到论文结论的复核记录

版本基线按提交固定。[#63](https://github.com/g2066203208-beep/voxel-frontier/commit/efcbbb9f70c9d7ae820c410b6de765500eefb5bd)给出重现期及同步响应，[#64交付](https://github.com/g2066203208-beep/voxel-frontier/commit/258cdf03550983c912bf689546de94f953c93848)保留排印稿，[#64复核](https://github.com/g2066203208-beep/voxel-frontier/commit/d2eab77d4e455ed044d56fdee507ca3fe2e84160)补充谱筛查，[#65](https://github.com/g2066203208-beep/voxel-frontier/commit/255a8f9c5ab4187ac61144dfd511aadcf413a33a)提供本轮起点。正文第2至5章以模型、分析步和响应量辨别来源。

## 实际核对深度

- [当前树索引](history.csv)记录255a8f9内工作室与研究目录的5874条路径。BLOB为在本次清单生成时核验过内容指纹的730份文件（含424份Markdown全文检索），TREE是只列Git对象的文件。专门的风场与动力审计另有指纹和原始路径。不能把索引数报为打开过的ODB数。
- [旧分支文本索引](audit/historical_text.csv)按[原跨分支快照](https://github.com/g2066203208-beep/voxel-frontier/actions/runs/49946486336/artifacts/17066493298)核对包SHA、CRC，逐份读入1047份去重文本，记录主题次数和内容指纹，用于检索原证据。全文机器检索与逐页人工审阅是不同层次。旧稿包含被后来原话修正的任务，不能作为新要求。
- 对照[REV22白皮书](../../governance/REV22_FIVE_POINT_WHITEPAPER_20261125.md)、[历史复用记录](../../governance/COMPLETED_RESEARCH_REUSE_20261217.md)、[模态来源](../../governance/V31_MODAL_EVIDENCE_20261215.md)、[前版回复](../2026-12-18-followup/ADVISOR_REPLY.md)及历次模型。REV22的30对接触、CDP卡和水平惯性输入是输入证据。R57采用低预压，BF1为独立接触对照，BF8固定模态子空间，R4代表算例为弹性混凝土和绑定接缝。R57出现过的材料卡不证明R4动力更新混凝土损伤。早期配筋、RNA、疲劳、推覆与材料试件仍见原存档。未将预检、受限时长试算、输入拒绝或部分收敛的预压归为已完成地震时程。
- [13项完成及1项中止](audit/jobs.csv)按Release 484239687的资产身份分列。W/C/K03/K05/H22共五项原生模态动力，J03/J05及Flat、Fine、Both、Cut共六项局部静力，N100/N120两项整塔初态。Bridge未平衡。更早的原构造风、组合、EQ04及IR120/140纯震，20 s单风直接动力和静力敏感性另列，均未重复求解。[本机10份输入、状态及ODB指纹](audit/native_readback.csv)与另行回读的W/C/纯震IR120分开。其他大文件沿用历史回读凭据，未声称本次重新打开了全部历史二进制。
- [三类303对帧](audit/paired_flange.csv)重新检查原构造与IR120的全法兰最大值。单风、组合各111帧，纯震81帧。原构造[纯震小表](../2026-12-17-inner-ring-study/EQ04_native/100_response.csv)只含初态和28 s控制帧，因此回到[完整81帧](../2026-12-17-flange-return/EQ04_frame_extrema.csv)核对，控制时刻、单元、积分点与两份归档一致。两种构造在三个荷载组的峰值时刻分别是56/57 s、28/43 s和57/57 s。比较的是同窗包络，不假定原改峰值同时出现。IR120全部303个保存时刻的全区最大值均较低，单风和组合各104帧超过295 MPa，纯震0帧。不能按帧数解释连续超限时间。
- [七度同一烈度三个水准](loads/I7_levels.csv)仅对既有带符号分量后处理。多遇组合为1.8267 m及0.9325 m/s²；罕遇组合为2.1349 m及2.1997 m/s²。多遇与6度设防的组合位移显示相同，原因是峰时地震位移仅数微米，不能据此认定输入相同。特征周期附近仍有短板，不作场址全谱验收。
- [沿高证据](global/data/profile_peaks.csv)以三份独立IR120 ODB为准。80个整秒场中，0.455 m近基底截面弯矩减小，109.55 m处由80.36增至84.69 MN·m。0.005 s历史中，位移和绝对加速度的组合峰时分别表现为部分抵消和同向增强。比较截面近似弯矩与支座弯矩须同采样，不将稀疏场帧当连续包络。

## 前四阶图件

1. [R57原始向量核对](modes/modal_evidence.json)使用[155节点的原始导出](../../he-response-reproduction/mass-and-stiffness/native_translation.npz)及[35个环](../../he-response-reproduction/r57-native/modal_sections.csv)并返回R57原始输入读质量点坐标。按真实高程排序，四阶顶环的X、Z值与独立数组之差均为0。塔身仅有横向环均值，不画竖向插值；原节点坐标、观测分量和放大倍数见mode_points.csv。
2. [R4四幅原生Viewer图](modes/)来自K05同一原始ODB的MODAL_30第1至4帧，按Y轴竖直显示，独立尺度只用于振型辨识。运行脚本时由环境变量TOWER_K05指定原ODB路径，运行 abaqus viewer noGUI=viewer.py。native6.py 仅将原图并排标阶并按节点绘制另一个模型的曲线。全程未启动求解作业。
3. 何泽瑜[9]学位论文原PDF第36及47页（印刷25及36页）表3-4、表4-1已核对。不同模型的自由衰减频率不能充当同一模型的四阶频率。R4与R57之间的差异也不能当作外部试验误差。

## 引用核对层次

[书目信息](audit/cross.json)为原稿40项DOI的Crossref返回，其中36项得到元数据；其余四项另核 [4 原刊](https://www.techno-press.org/download.php?journal=scs&num=3&ordernum=8&volume=44)、[8 作者记录](https://orcid.org/0000-0003-2378-5659)、[34 原刊](https://www.tynxb.org.cn/CN/10.19912/j.0254-0096.tynxb.2024-2428)、[46 数据目录](https://cds.climate.copernicus.eu/stac-browser/collections/reanalysis-era5-single-levels)。版本引用改为[实算OpenFAST 3.5.3](https://openfast.readthedocs.io/en/v3.5.3/)。[在役混塔辨识](https://www.frontiersin.org/journals/built-environment/articles/10.3389/fbuil.2025.1728006/full)供区分实测与模拟，不移用异构塔的频率。元数据核对不等于每篇文献及付费标准的全文逐条校勘。
