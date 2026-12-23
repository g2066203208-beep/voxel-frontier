# 11.4 m/s 正常湍流输入与已完成计算的重叠区间

## 基准风的可比性

本次复用既有额定风输入，未再次求解该风场或机组。核对对象是 [native-full-11.4-NTM](https://github.com/g2066203208-beep/voxel-frontier/tree/617f15d48c15bbdc6d715b50490b20ae61ecf6b2/public/thesis-studio/wind-figures/native/native-full-11.4-NTM)，区别于早期36组风况中的其他随机种子。

1. [TurbSim原输入](NTM114.inp)与9.343881、15、19.20214、24 m/s四组正常湍流的输入逐行核对，仅第40行的 URef 不同。四组与额定风均为同一随机种子20261124、IECKAI、A类、51×51网格、16个塔身附加点、700 s、0.05 s步长。[旧风场审计表](archive_audit.json)与[风轮计算配置原件](https://github.com/g2066203208-beep/voxel-frontier/blob/255a8f9c5ab4187ac61144dfd511aadcf413a33a/public/thesis-studio/inp-archive/R47_RNA_WIND_GATE/global/NTM/run_config.json)及塔身统计表记录的 BTS 摘要相同。历史原始 BTS 全文件未重新取得，故未对其全网格重新解码。
2. [机组输入核查](compatibility.json)表明五组 OpenFAST 求解器、ROSCO 2.6.0 控制器、主 FST 与 AeroDyn 输入摘要相同。该控制器为既往研究的固定替代版本，与最初历史 DLL 是否逐字节相同仍未证实。[额定风配置摘录](r47b_configuration.json)未包含原本地路径编辑记录。塔身采用独立分布风阻计算，OpenFAST 自带塔身气动力选项关闭。
3. 从[已有风轮档案](../../../../2026-12-19-advisor-scope/wind_readback/README.md)读取 R47B 的惯性系六分量，按同一坐标变换将轮毂力矩移至高程160 m的参考点，并读取36段塔身的144个端力幅值。统一采用100.00～699.95 s的12000个样本，结构步时间零点对应原风场100 s，沿用前10 s的相同平滑加载函数。[重建校验](rated.json)表明180万个幅值与已归档输入 K4_CAP5/R57_K4_CAP5_NTM_EQ04.inp 的风荷载部分逐点比较，各通道最大绝对差除以该通道绝对峰值的最大值为4.22×10⁻¹³。这里仅复核风幅值，未复用该文件的地震输入。

## 已有求解与原生输出范围

| 既有标签 | 构造及荷载 | 原生步末 / s | 场帧数 | 旧分析实际使用 |
|---|---|---:|---:|---|
| W100 | 原构造、单风 |600|601|前110 s|
| W | IR120、单风 |110|111|前110 s|
| C100 | 原构造、单风叠加EQ04 |600|601|前110 s|
| C | IR120、单风叠加EQ04 |110|111|前110 s|

[各步来源及摘要](legacy_windows.json)来自[原生作业档案](https://github.com/g2066203208-beep/voxel-frontier/tree/255a8f9c5ab4187ac61144dfd511aadcf413a33a/research/wind-tower/manuscript-history/2026-12-18-native-i9/data)。W100的求解时长已覆盖278.995 s，旧高频导出与整秒摘录只覆盖0～110 s，不能将摘录截至110 s写成原模型只算了110 s。IR120的W和C缺少110 s以后的原生结果。旧组合使用EQ04，不能冒充此轮EQ07情景。

[IR120场输出检查](../../../../2026-12-19-advisor-scope/global/extract_ir120.py)在同相取样帧中核对原生A场仅含一个参考点。原构造W100的字段表虽列A，但[由原构造生成IR120的脚本](https://github.com/g2066203208-beep/voxel-frontier/blob/255a8f9c5ab4187ac61144dfd511aadcf413a33a/research/wind-tower/manuscript-history/2026-12-18-native-i9/build.py)仅修改相应部件、材料及步时长，沿用原有输出请求。因此未发现可直接引用的塔身沿高加速度。本项依据作业输出请求和历史核对推断，未重新打开W100原始ODB。

## 逆算的独立对照值

[原始导出表的校验信息](legacy_sources.json)记录了两个模型、四份文件的提交和散列。两个单风模型均读取22001个原始参考点样本和111个场帧。每项按相同结构步时间取30.00～110.00 s内的81个整秒时刻，累计162组，未平移或插值。按组合工况30 s起震的约定，eq_phase_s=step_s−30，取值0～80 s。单风自身未施加地震。未发现旧数据时钟偏移。

- [legacy_rp.csv](legacy_rp.csv)对应[高频提取脚本](https://github.com/g2066203208-beep/voxel-frontier/blob/255a8f9c5ab4187ac61144dfd511aadcf413a33a/research/wind-tower/manuscript-history/2026-12-18-native-i9/hist.py)。U1、U3为高程160 m的Node ASSEMBLY.1水平位移，单位m。A1、A3为该参考点的水平加速度，单位m/s²。单风时地面加速度为零。RF1、RF3为塔底混凝土及预应力筋支承反力合量的分量，单位N。M1、M3是各支承节点位置向量与反力叉积的求和分量，单位N·m。
- [legacy_fields.csv](legacy_fields.csv)对应[场提取脚本](https://github.com/g2066203208-beep/voxel-frontier/blob/255a8f9c5ab4187ac61144dfd511aadcf413a33a/research/wind-tower/manuscript-history/2026-12-18-native-i9/extract.py)。其中U1、U3为158 m钢塔顶环节点平均值，U13为其水平合量，不能与160 m参考点混用。flange为重力末态与扰动六分量在相同材料点相加后得到的全法兰Mises最大值，flange_el与flange_ip为对应单元、积分点，S11至S23为该点的六个总应力分量，均按MPa记录。at6082_6、at6114_6、at6734_7为指定积分点的重建等效应力。inner、anchor、outer分别采用半径不大于2.15 m、与1.75 m之差不大于0.05 m、不小于2.35 m的筛选范围。
- 已与[以往法兰原改逐帧对照](../../../../2026-12-19-advisor-scope/v07/analysis/flange_frame_check.csv)逐一核对162个保存帧最大值。原构造单风最大值342.043774 MPa出现在56 s的6114号单元第5积分点，IR120最大值318.613165 MPa出现在57 s的4992号单元第8积分点。57 s时原构造同刻值为342.033529 MPa。

若从相同构造、初态、风载、时钟和线性算子下的两项同比例地震组合逆算单风，先核查地面输入的两分量满足同一倍率。只能对同一时刻、同一点的有符号响应分量作线性运算。应力需先在相同积分点还原张量再求等效应力和极值。旧表是核对依据，未将逆算值当作独立原生单风求解。

## 复核方法

运行 `python -B make_rated.py DATA EQARCHIVE WORK`，DATA为旧风荷载工作目录，EQARCHIVE为higher-seismic-candidate-INPs.zip，WORK为荷载输出目录。随后以 `python -B verify_compatibility.py DATA WORK` 核对五组输入。运行 `python -B legacy_overlap.py CHECKOUT` 从指定原提交的仓库目录读取旧CSV，也可用 `--remote` 替代CHECKOUT从固定提交读取四个小型CSV档案。
