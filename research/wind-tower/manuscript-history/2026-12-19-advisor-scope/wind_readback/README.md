# 第三章风荷载原生数据回读

基准为 [PR #65 研究档案](https://github.com/g2066203208-beep/voxel-frontier/tree/255a8f9c5ab4187ac61144dfd511aadcf413a33a)。本次只读历史文件，未调用 TurbSim、OpenFAST 或 Abaqus 求解。所有哈希均为 SHA-256。各脚本在所在目录输出 JSON，所需环境为 Python 3.11 以上、NumPy、requests 及对上述 GitHub 文件的读取权限。

## 1　36组 OpenFAST 原始输出

执行 `python outb_read.py <含CASES子目录的目录>`。来源见 [原生压缩包清单](https://github.com/g2066203208-beep/voxel-frontier/blob/255a8f9c5ab4187ac61144dfd511aadcf413a33a/research/wind-tower/archive/local-assets-20261004-supplement/file-manifest.json)。[historical36.json](historical36.json) 逐项给出压缩包和成员路径、指纹及峰值时刻。本次读取本机 36 份已解出的原始 OUTB，合计 255 189 960 字节，各文件均与该清单的成员指纹一致。每份均为 FileID 4、295 通道、12 001 个时刻，时间为 100.00～700.00 s，间隔 0.05 s。

按文件头的缩放及偏移量还原通道。对每份文件分别核对 [13 个通道均值](https://github.com/g2066203208-beep/voxel-frontier/blob/255a8f9c5ab4187ac61144dfd511aadcf413a33a/public/thesis-studio/wind-figures/wind36-review/openfast-36.csv)，各通道沿用原单位，最大数值绝对差为 2.91×10⁻¹¹。以同一时刻 TwrBsMxt、TwrBsMyt 平方和开根号，换算为 MN·m 后取峰值，相对[存档峰值表](https://github.com/g2066203208-beep/voxel-frontier/blob/255a8f9c5ab4187ac61144dfd511aadcf413a33a/public/thesis-studio/primary-data/wind-36-envelopes.csv)的最大绝对差为 5.69×10⁻¹⁴ MN·m 以内。同样处理 YawBrTDxp、YawBrTDyp。两指标最大值均出现在 U09p343881_ETM_S06，水平合位移 2.18765 m（652.70 s），塔底水平合弯矩 344.01275 MN·m（652.50 s）。该批用于整机统计。

## 2　额定风速的风轮六分量

同一脚本另读 [blade-aero](https://github.com/g2066203208-beep/voxel-frontier/tree/255a8f9c5ab4187ac61144dfd511aadcf413a33a/public/thesis-studio/wind-figures/blade-aero) 下 NTM、1ETM 两份原始 OUTB，各 33 191 310 字节、1 381 通道、12 001 时刻，指纹均与各自 result_receipt.json 相符。轮毂轴系六通道与各自 rotor_aero_wrench.csv 全时程逐项相等，见 [rated_aero.json](rated_aero.json)。

[R54 整体分析输入](https://github.com/g2066203208-beep/voxel-frontier/tree/255a8f9c5ab4187ac61144dfd511aadcf413a33a/public/thesis-studio/inp-archive/R54_GLOBAL_WRENCH) 的两份移动轮毂全局轴系 CSV 指纹均与该目录 receipt.json 相符。该记录中的源 OUTB 指纹与上述两份 blade-aero 原始文件不同。取同一时刻、同为移矩前的力及力矩，比较两批文件各自的三分量模长，最大绝对差在 NTM 下为 15.619 N 和 440.918 N·m，在 1ETM 下为 23.067 N 和 694.040 N·m。此项为跨文件的模长比较，不能代替分量级旋转校核，也不能据此断言二者同源。未以 blade-aero 替换 R54 结构输入。

### 找回 R54 实际源文件及坐标分量核对

根据 [R54 来源工作流](https://github.com/g2066203208-beep/voxel-frontier/blob/255a8f9c5ab4187ac61144dfd511aadcf413a33a/.github/workflows/r54-global-wrench-postprocess.yml) 找回 [Actions 运行 45616279438](https://github.com/g2066203208-beep/voxel-frontier/actions/runs/45616279438) 的两份 700 s 归档（15023014362、15024656047）。先用 GitHub 返回的归档 SHA-256 核验，再将两份 OUTB 与 R54 的 source_outb_sha256 逐件比对，均一致。各份 33 335 514 字节、1 387 通道、12 001 个时刻。原归档的风场配置指纹分别与两份 11.4 m/s 风场 audit.json 一致。为保留研究原件，仅将每份归档内原字节的 OUTB、六分量 CSV、结果记录 JSON 重新打包在 [archives](archives) 中，未复制其他模型或机器配置。原压缩包、成员及风场指纹见 [r47b_sources.json](r47b_sources.json)，新包指纹和分量核对见 [r47b.json](r47b.json)。执行 `python r47b.py` 可直接从长期保留的输出包复核，原 Actions 包可用时另可执行 `python r47b.py --prepare NTM.zip 1ETM.zip` 重建。

1. 逐通道解码 RtAeroFxh 至 RtAeroMzh，均与前述 blade-aero 的轮毂轴系导出文件逐点一致。R47B 另有惯性系 RtAeroFxi 至 RtAeroMzi 六通道。两轴系分别量化，力和力矩的模长差均小于两组通道量化半步长的欧氏范数之和。NTM 的界值为 16.303 N、622.567 N·m，1ETM 为 23.832 N、906.774 N·m。
2. [R47B 原始导出脚本](https://github.com/g2066203208-beep/voxel-frontier/blob/255a8f9c5ab4187ac61144dfd511aadcf413a33a/public/thesis-studio/inp-archive/R47_RNA_WIND_GATE/prepare_global_output.py) 将 OpenFAST 惯性系的力和力矩各自从 (x,y,z) 排列为 (x,z,−y)，R54 再将该中间系 (X,Y,Z) 变换为 (−Z,Y,X)，故最终对应 (y,z,x)。直接按列相减会将不同方向误配，NTM 和 1ETM 力矩数值差可达 2.20×10⁷ 和 3.22×10⁷ N·m。该误配量仅保留为诊断，不能视作荷载误差。
3. 按两级变换逐点核对后，原始 OUTB 对 R47B CSV 及直接对 R54 CSV 的力和力矩最大分量差分别小于 5.01×10⁻⁷ N、5.01×10⁻⁶ N·m，与 CSV 科学计数法保留 12 位小数的精度相符。R47B CSV 转到 R54 后与其归档值逐项相等。该步只旋转坐标，力矩仍以运动轮毂为参考点。

### 表3-11及实际输入幅值

执行 `python wrench.py` 直接读取 R54 全局轴系时程与 [R55 输入包](https://github.com/g2066203208-beep/voxel-frontier/tree/255a8f9c5ab4187ac61144dfd511aadcf413a33a/public/thesis-studio/inp-archive/R55_FULL_WIND_EQ_DIAGNOSTIC)，结果见 [wrench.json](wrench.json)。保留 100≤t<700 s 的 12 000 点，令风载步时间从零开始。根据原始坐标按式（3-43）逐分量计算参考点力矩。两组时程的原点力矩最大分量残差均为 5.96×10⁻⁸ N·m。表3-11 的 12 个峰值均复现，控制时刻均在 10 s 之后。另按三次多项式平滑段（0≤t≤10 s 内乘以 3(t/10)²−2(t/10)³）独立计算幅值。对两份原始 ZIP 和其中的 wind_amplitudes.inc、cload_aligned.inc 逐项核对指纹及 150 组幅值与集中荷载的数量，并核对参考点 6 个自由度与幅值的对应关系。逐点核对共 144 000 个数，力和力矩的最大绝对差分别小于 7.0×10⁻¹⁰ N、9.4×10⁻⁹ N·m。该结果仅检验固定名义几何下由轮毂至参考点的荷载转移及输入文件。

## 3　TurbSim 风场

执行 `python bts_read.py U09p343881_ETM_S01.bts`，参数可为含目录的绝对路径，也可追加其余完整历史 BTS。明细见 [bts.json](bts.json)。

* 历史 36 组逐个将 [清单](https://github.com/g2066203208-beep/voxel-frontier/blob/255a8f9c5ab4187ac61144dfd511aadcf413a33a/research/wind-tower/archive/local-work-evidence-20261004/003_BTS_FILE_MANIFEST.csv) 与 [LFS 指针](https://github.com/g2066203208-beep/voxel-frontier/tree/255a8f9c5ab4187ac61144dfd511aadcf413a33a/research/wind-tower/archive/local-large-assets-20261004/turbSim-36/inputs) 的长度、指纹比对，并从每个二进制对象读取前 16 000 字节，覆盖 166 字节文件头及 15 606 字节完整首帧。核对网格 51×51、附加塔身点 0、步数 28 000、步长 0.025 s、名义风速和文件总长 436 968 166 字节。仅 U09p343881_ETM_S01 另有本机完整文件，已验证全文件指纹，扫描三分量编码范围，取网格中心 100≤t<700 s 的 24 000 个纵向速度样本，均值 9.44872 m/s，样本标准差 3.39408 m/s。其余 35 组未作全文件哈希核验。
* [额定风场档案](https://github.com/g2066203208-beep/voxel-frontier/tree/255a8f9c5ab4187ac61144dfd511aadcf413a33a/public/thesis-studio/wind-figures/native) 中两份 native-pilot-11m4 试算 BTS 均已读取全文件、计算指纹并解析头和首帧。其网格 11×11、附加塔身点 4、2 400 步，不能代替正式风场。
* 在已检索的本机研究目录及上述 native-full-11.4 档案中，未定位到两份正式风场的完整原始 BTS。仅核对 audit.json 和 hub_uvw.csv。记录载明 51×51、附加塔身点 16、14 000 步、步长 0.05 s，每份应为 219 828 166 字节。各 12 000 点轮毂导出序列的纵向均值及样本标准差分别为 NTM 11.495、2.176 m/s 和 1ETM 11.547、3.377 m/s。以双精度汇总时，三分量均值与记录值的最大绝对差分别为 4.38×10⁻⁷ 和 2.12×10⁻⁵ m/s。执行 `python hub_precision.py` 保持各样本数值不变，采用单精度沿时间轴计算，两工况三个方向的均值与样本标准差均逐项精确复现记录值，见 [hub_precision.json](hub_precision.json)。差异可由汇总精度解释。纵向均值按论文保留三位小数时一致。正式风场原始指纹源自历史记录，未独立重算。
* 检索范围包括本机研究盘、工作目录、对应 Git LFS 缓存的 BTS 文件名与对象指纹。[早期工作流](https://github.com/g2066203208-beep/voxel-frontier/blob/255a8f9c5ab4187ac61144dfd511aadcf413a33a/.github/workflows/native-blade-aero-20261125.yml) 指向的 [Actions 运行 45422889134](https://github.com/g2066203208-beep/voxel-frontier/actions/runs/45422889134) 仍列有六个风场图件包，按 native-full-11.4-NTM-bts、native-full-11.4-1ETM-bts 两名称精确查询均未返回原始风场包。该检索记录不排除其他副本。
