# 三档风速的荷载传递与基准回放

[开工记录](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-7879489574) · [研究设计及两风样本试算](../2026-12-20-wind-pairing/README.md) · [原始额定输入回读](../2026-12-19-advisor-scope/wind_readback/README.md)

## 基准验证

[载荷映射](transfer.py)从两份 11.4 m/s 原始风轮 OUTB 读惯性坐标六分量，转到整塔坐标 (y,z,x)，按名义初始几何移矩到 160 m 参考点。塔身沿用同风场的上下端点等效力，维持投影基底原有幅值符号及自由度对应。风场计时区间 [100,700) s，局部时间 0～599.95 s，每 0.05 s 一个样本。前 10 s 用三次平滑加载。两组每组 150 条幅值、12 000 个时刻，逐点核对共 3 600 000 个值。见[各通道误差](baseline/rated_channel_checks.csv)与[传力核验](baseline/wind_transfer.json)。核验指标为各通道最大绝对差除以原通道绝对峰值。

[BF8 回放](bf8_pair.py)复用[既有投影矩阵](../../simplified-study/2026-12-03/inputs/)和带有调幅记录的归档。按原档参数逐波还原基准幅值，双分量共用倍率，并用[原23项响应](baseline/baseline23.csv)检验还原结果。基准阻尼比 1%，30 s 起震，结构积分步长 0.005 s。对14项额定组合进行同步加载独立积分检查，另逐项回读有符号分量。在原表记录的精度内，14项同窗比较的126个量、42个峰时及14个控制筋号均相符。[积分核验](baseline/direct_checks.csv) · [原23项复核](baseline/verification.json) · [独立读取](baseline/readback.json)。

## 非额定风场的输入准备

在有足够空间的独立目录中以 Python 3.11 或以上运行，需 requests、NumPy、SciPy 和 Git。用环境变量 REPO 指向本仓库的工作树。先运行 native.py setup 和 restore.py，再运行 bts.py。仅对通过风场检查的工况运行 native.py，参数为对应的 native-full-风速-湍流类型目录名。四个工况分别采用 9.343881、19.20214 m/s 和 NTM、1ETM，保留 [既有同源风场参数](../../../../public/thesis-studio/wind-figures/native/)和[塔身分布荷载](../../../../public/thesis-studio/wind-figures/tower-drag/statistics.csv)。输入文件由固定 Git 提交取回并逐项校验。恢复时采用原版 TurbSim、OpenFAST v3.5.3 和原分析所用替代控制器 ROSCO 2.6.0。对照 BTS 时另算只替换描述字段的内存摘要，磁盘上生成的原始文件保持原样。OpenFAST 输入按额定 R47B 版本恢复并核对 17 个模型文件。额定工况不启动新求解。

[批处理](run_all.ps1)依次完成气动力传递、模态投影、时程响应与独立读回。ResearchRoot 指向 research/wind-tower，RatedArchives 指向 2026-12-19-advisor-scope/wind_readback/archives，Archive 为原地震输入归档 higher-seismic-candidate-INPs.zip（SHA-256 以 bf8_pair.py 的 ARCHIVE 为准），WindRoot 为上述独立目录，LargeRoot 和 Report 分别指定有符号时程与表格输出。BaselineOnly 开关只回放额定输入。基准核验以及各工况参数为方法记录，非额定响应以实际另附结果为准。
