# 风与地震荷载作用下钢—混凝土混合塔筒动力响应及结构性能研究

**V32 · 2026 年 12 月 30 日 · 硕士专业学位论文校阅稿**

[论文工作室](https://g2066203208-beep.github.io/voxel-frontier/thesis-studio/#thesis) · [六章正文](source/manuscript.md) · [可编辑 Word](release/Thesis.docx) · [排印 PDF](release/Thesis.pdf) · [图表与公式检索](https://g2066203208-beep.github.io/voxel-frontier/thesis-studio/study-v32.html) · [结构化正文](source/manuscript.json)

论文以 158 m 钢—混凝土混合塔筒和 10 MW 参考机组为对象。正文、图表和参考文献采用同一套编号。工作室提供段落阅读、原尺寸图件和公式排版。引用页码时请使用 PDF 内印刷页号，正文第 1 页是 PDF 第 8 页。

## 从问题读到计算

|问题|核查位置|可复核的结果|
|---|---|---|
|塔顶位移最大时能否代表法兰内力最大时|第 4.4、4.5 节|[D05 和 D07 的控制时刻](results/operating_segments.csv) · [塔段转角贡献](results/height_shares.csv)|
|合弯矩对风震比例的敏感性如何改变选时|第 4.6.1 至 4.6.3 节|[逐组筛选](results/selection_summary.csv) · [总帧数相同时的分配](results/allocation_summary.csv) · [独立检验](results/allocation_verified.csv)|
|两种输出间隔怎样同时约束截面与监测点的峰值误差|第 4.6.4、4.6.5 节|[保留时段](results/mixed_blocks.csv) · [段数下界](results/mixed_witness.csv) · [原时程核查](results/verified_mixed_raw.csv) · [全板补充条件](results/whole_plate_verification.csv)|
|同一条厚向截线处的变化能否代表整片法兰|第 5.4.5、5.4.6 节|[截面项](results/line_terms.csv) · [分区面积](results/spatial_measures.csv) · [周向对应位置](results/cyclic_scores.csv)|
|改型前后的静力解能否估计动力应力|第 5.5.1 至 5.5.3 节|[空间误差](results/structure_summary.csv) · [全板对照](results/spatial_prediction.csv)|
|多少动力时刻足以限制校准残差的放大|第 5.5.4 至 5.5.6 节|[候选和下界](results/calibration_counts.csv) · [保留旧时刻的代价](results/calibration_locked.csv) · [整条荷载留出](results/excluded_verified.csv) · [张量残差](results/residual_terms.csv)|

[第 6.2 节](https://g2066203208-beep.github.io/voxel-frontier/thesis-studio/?section=6.2#thesis) 汇总两项贡献。三截面连续比例试验和五项多间隔试验的变量、读取单元与约束不同。前者按帧计，后者按段计，两者不能直接比较数量。三层和六层实体网格的改型试验分开报告。校准的放大限值只控制方向覆盖，两组风荷载均给出了放大限值改善而内区误差增加的反例。[相近方法及差异](source/evidence/claims.md) · [计算说明](README.md) · [复算范围](REPRODUCE.md)

## 图、表与文献

- [图件登记](source/evidence/figures.csv) 逐图列出编号、题名、单位、页码、数据与程序、像素、排印宽度、实际分辨率和 SHA-256。[26 幅矢量图](source/vector/)由数值或确定的几何及分析步骤生成，另有 26 幅归档图和 2 幅开放许可论文图。[图源与署名](source/evidence/illustrations.md) 给出图 1-2、1-3 的原文、图号和许可。模式图上的放大变形不能按实际位移读取。
- [72 张表](source/evidence/tables.csv) 含表头、行列数、表注和正文定位码。[104 个公式](source/evidence/equations.csv) 含 LaTeX 原式。图、表、式均可按印刷页和 PDF 页定位。
- [125 项文献](source/evidence/bibliography.csv) 与 [逐处引文](source/evidence/citations.csv) 可按序号对照。[核读段落及图表](source/evidence/passages.csv) 区分出版原文、作者版和其他可核来源。[标准版本](source/evidence/standards.csv) 区分已核条文和目录信息。详见[检索范围及限制](source/evidence/READING.md)。
- 文献原图、既有计算图、用数值重绘的曲线分别标注。目录里早先归档的风场对照图仍保留。本版涉及 36 个风场的三幅图使用重新读取归档文件后生成的图件，文件名及 SHA-256 以本版图件登记为准。

## 排印修订记录

本版在转为 PDF 后逐字核对了行末标点。早先排印件有 18 个段落因转换时的换行丢失了 11 个逗号、6 个句号、2 个顿号。微调这 18 段的字距后，三类标点在 Word、导出稿和矢量 PDF 中分别为 2 635、2 529、733 个。Word 的正文字符、图像、公式和表格保持不变，123 个标题和全部图、表、公式页码一致。已将标点核对纳入排印检查程序。

## 校验与复排

在本目录下运行。建议在工作副本中操作，先核对原文件再生成新文件。`SHA256SUMS` 覆盖数值研究材料，`PUBLICATION.sha256` 覆盖本版正文、图件、排印件、数据表与相应的程序。

```sh
sha256sum -c --quiet SHA256SUMS
sha256sum -c --quiet PUBLICATION.sha256
python3 -m pip install -r paper/requirements-publication.txt
python3 -B replay.py --workers 3 --result-dir replayed --check
python3 -B paper/figsrc/plots.py
```

简化输入可以复算 58 张数值结果表。另有 10 张表的核对需要完整的归档时程或张量场，条件见 [REPRODUCE.md](REPRODUCE.md)。绘图程序直接使用本目录的数值表。要独立还原 36 个 TurbSim 风场和对应的 36 组 OpenFAST 输出，另行取得 [0ea8838 版归档](https://github.com/g2066203208-beep/voxel-frontier/tree/0ea88380ec8889825d11259fbee9cb8e0ed2822c)，以该版本仓库根目录为参数运行 `python3 paper/figsrc/wind_archive.py --from-checkout PATH`，文件清单及摘要见 [wind_sources.csv](paper/data/wind_sources.csv)。

本版采用 Linux、CPython 3.12.14、Pandoc 3.1.11.1、LibreOffice 26.8.0.0.alpha0、Inkscape 1.4 和 XeLaTeX。需有 Noto CJK 简体中文字体、Liberation Serif、Latin Modern 及其数学字体、preview 和 unicode-math 宏包。先由 Pandoc 将 LaTeX 转为可编辑的 Word 数学对象，生成带目录域的 Word，再从同一文档输出 PDF。在已核定的矩形范围内嵌入矢量公式和矢量图。检查程序读取编号、坐标、文字和链接，比较替换范围外的页面像素。版式或依赖变化时应重新检查分页。

```sh
mkdir -p checks
export FONTCONFIG_FILE="$PWD/paper/print/fonts.conf"
python3 -B paper/print/make_book.py checks/Thesis.docx paper/print/page_cache.json
soffice -env:UserInstallation=file://"$PWD/checks/office" --headless \
  --convert-to 'pdf:writer_pdf_Export:{"UseLosslessCompression":{"type":"boolean","value":"true"},"ReduceImageResolution":{"type":"boolean","value":"false"}}' \
  --outdir checks checks/Thesis.docx
python3 -B paper/print/examine.py checks/Thesis.pdf checks/Thesis --links
python3 -B paper/print/press.py checks/Thesis.pdf checks/Thesis-print.pdf --work checks/typesetting
python3 -B paper/print/register.py checks/Thesis.docx checks/Thesis.numbers.json
python3 -B paper/print/validate.py checks/Thesis.docx checks/Thesis.pdf \
  checks/Thesis-print.pdf checks/typesetting/Thesis-print.layout.json --report checks/audit.json
```

Word 的目录包含 123 个可更新的页码域。另一套字体或渲染程序可能改变分页。复排后如目录页码变化，可把生成的 `checks/Thesis.pages.json` 作为 `make_book.py` 第二个参数复排，并复查目录和各级标题。PDF 的软件标识及创建时间可能不同。当前版共 177 个 PDF 页面，检验结果见 [book.json](source/evidence/book.json)。

|文件|SHA-256|
|---|---|
|Thesis.docx|`a00535f1eacc8344a976c47737cb35f41b474951822f4cfcf52a7bb5ac86908a`|
|Thesis.pdf|`34320d11e3697b95f307984ce5e1fc852dfcc0630b01c69ed06376cb86c7c884`|

本版依据既有数值档案和独立后处理编制。结果限于给定模型、荷载、时刻及空间观测范围。正式归档前应由作者核准身份页、学校版式、材料与荷载标准适用条文及软件授权记录。未附受限原件。
