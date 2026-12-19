# 第三章风荷载原生数据回读

基准为 [PR #65 研究档案](https://github.com/g2066203208-beep/voxel-frontier/tree/255a8f9c5ab4187ac61144dfd511aadcf413a33a)。本次只读历史文件，未调用 TurbSim、OpenFAST 或 Abaqus 求解。所有哈希均为 SHA-256。各脚本在所在目录输出 JSON，所需环境为 Python 3.11 以上、NumPy、requests 及对上述 GitHub 文件的读取权限。

## 1　36组 OpenFAST 原始输出

执行 `python outb_read.py <含CASES子目录的目录>`。来源见 [原生压缩包清单](https://github.com/g2066203208-beep/voxel-frontier/blob/255a8f9c5ab4187ac61144dfd511aadcf413a33a/research/wind-tower/archive/local-assets-20261004-supplement/file-manifest.json)。[historical36.json](historical36.json) 逐项给出压缩包和成员路径、指纹及峰值时刻。本次读取本机 36 份已解出的原始 OUTB，合计 255 189 960 字节，各文件均与该清单的成员指纹一致。每份均为 FileID 4、295 通道、12 001 个时刻，时间为 100.00～700.00 s，间隔 0.05 s。

按文件头的缩放及偏移量还原通道。对每份文件分别核对 [13 个通道均值](https://github.com/g2066203208-beep/voxel-frontier/blob/255a8f9c5ab4187ac61144dfd511aadcf413a33a/public/thesis-studio/wind-figures/wind36-review/openfast-36.csv)，各通道沿用原单位，最大数值绝对差为 2.91×10⁻¹¹。以同一时刻 TwrBsMxt、TwrBsMyt 平方和开根号，换算为 MN·m 后取峰值，相对[存档峰值表](https://github.com/g2066203208-beep/voxel-frontier/blob/255a8f9c5ab4187ac61144dfd511aadcf413a33a/public/thesis-studio/primary-data/wind-36-envelopes.csv)的最大绝对差为 5.69×10⁻¹⁴ MN·m 以内。同样处理 YawBrTDxp、YawBrTDyp。两指标最大值均出现在 U09p343881_ETM_S06，水平合位移 2.18765 m（652.70 s），塔底水平合弯矩 344.01275 MN·m（652.50 s）。该批用于整机统计。

## 2　额定风速的风轮六分量

同一脚本另读 [blade-aero](https://github.com/g2066203208-beep/voxel-frontier/tree/255a8f9c5ab4187ac61144dfd511aadcf413a33a/public/thesis-studio/wind-figures/blade-aero) 下 NTM、1ETM 两份原始 OUTB，各 33 191 310 字节、1 381 通道、12 001 时刻，指纹均与各自 result_receipt.json 相符。轮毂轴系六通道与各自 rotor_aero_wrench.csv 全时程逐项相等，见 [rated_aero.json](rated_aero.json)。

[R54 整体分析输入](https://github.com/g2066203208-beep/voxel-frontier/tree/255a8f9c5ab4187ac61144dfd511aadcf413a33a/public/thesis-studio/inp-archive/R54_GLOBAL_WRENCH) 的两份移动轮毂全局轴系 CSV 指纹均与该目录 receipt.json 相符。该记录中的源 OUTB 指纹与上述两份 blade-aero 原始文件不同。取同一时刻、同为移矩前的力及力矩，比较两批文件各自的三分量模长，最大绝对差在 NTM 下为 15.619 N 和 440.918 N·m，在 1ETM 下为 23.067 N 和 694.040 N·m。此项为跨文件的模长比较，不能代替分量级旋转校核，也不能据此断言二者同源。未以 blade-aero 替换 R54 结构输入。

## 3　TurbSim 风场

执行 `python bts_read.py U09p343881_ETM_S01.bts`，参数可为含目录的绝对路径，也可追加其余完整历史 BTS。明细见 [bts.json](bts.json)。

* 历史 36 组逐个将 [清单](https://github.com/g2066203208-beep/voxel-frontier/blob/255a8f9c5ab4187ac61144dfd511aadcf413a33a/research/wind-tower/archive/local-work-evidence-20261004/003_BTS_FILE_MANIFEST.csv) 与 [LFS 指针](https://github.com/g2066203208-beep/voxel-frontier/tree/255a8f9c5ab4187ac61144dfd511aadcf413a33a/research/wind-tower/archive/local-large-assets-20261004/turbSim-36/inputs) 的长度、指纹比对，并从每个二进制对象读取前 16 000 字节，覆盖 166 字节文件头及 15 606 字节完整首帧。核对网格 51×51、附加塔身点 0、步数 28 000、步长 0.025 s、名义风速和文件总长 436 968 166 字节。仅 U09p343881_ETM_S01 另有本机完整文件，已验证全文件指纹，扫描三分量编码范围，取网格中心 100≤t<700 s 的 24 000 个纵向速度样本，均值 9.44872 m/s，样本标准差 3.39408 m/s。其余 35 组未作全文件哈希核验。
* [额定风场档案](https://github.com/g2066203208-beep/voxel-frontier/tree/255a8f9c5ab4187ac61144dfd511aadcf413a33a/public/thesis-studio/wind-figures/native) 中两份 native-pilot-11m4 试算 BTS 均已读取全文件、计算指纹并解析头和首帧。其网格 11×11、附加塔身点 4、2 400 步，不能代替正式风场。
* 在已检索的本机研究目录及上述 native-full-11.4 档案中，未定位到两份正式风场的完整原始 BTS。仅核对 audit.json 和 hub_uvw.csv。记录载明 51×51、附加塔身点 16、14 000 步、步长 0.05 s，每份应为 219 828 166 字节。各 12 000 点轮毂导出序列的纵向均值及样本标准差分别为 NTM 11.495、2.176 m/s 和 1ETM 11.547、3.377 m/s。三分量均值与记录值的最大绝对差分别为 4.38×10⁻⁷ 和 2.12×10⁻⁵ m/s。1ETM 的差异超过 10⁻⁵ m/s，原因未定。纵向均值按论文保留三位小数时一致。正式风场原始指纹源自历史记录，未独立重算。
