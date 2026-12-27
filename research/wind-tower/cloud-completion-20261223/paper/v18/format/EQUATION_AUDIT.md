# 原公式校对与排印核查

[研究稿 V31-R52-05](https://github.com/g2066203208-beep/voxel-frontier/blob/255a8f9c5ab4187ac61144dfd511aadcf413a33a/public/thesis-studio/editor-data/manuscript-advisor-v31.json) 中 66 个带公式源码的条目与 [17-T1](https://github.com/g2066203208-beep/voxel-frontier/blob/c16e6a6cc4c60af19f6ab3ccf1637ebba69638fb/research/wind-tower/cloud-completion-20261223/paper/v17/manuscript-advisor-v31.json) 对照。按表达式逐项求摘要后发现后者 65 个条目均有完全相同的来源。移出的唯一条目为旧式（3-41）疲劳等效载荷，对应 b0535。它只在历史排版回归文件中出现。旧（3-42）至（3-47）依次变为（3-41）至（3-46）。详见[逐式对照](equation_crosswalk.csv)。

在本机以 Pandoc 3.9 转换，校正两处过时罗马体命令的排印写法后，得到 66 个可编辑 OMML 公式。WPS 12.0 打开工作副本，正文 72 段、公式对象 66、导出 6 页。逐页检视 6 页图像，逐页均有 11 个表达式及右侧编号，含分式、根式、分段、向量和积分。该文件只用于还原老稿表达式的版面问题，不判定公式的学术适用性。新稿公式、编号另行核对。

[Word 校样](legacy_proof.docx) · [公式源](legacy66.json) · [转换程序](math_native.py) · [隔离导出](print_doc.py)

- 本机公式校样 DOCX 的 SHA-256 为 6d3bd21964fe917a0d6ca97ed4c4bf1082f4d8174d2bba10eb976b9da0be4d18。
- 本机导出 PDF 的 SHA-256 为 7f144bfa2120784157cf91b79fcbebb6cfd87608f5b4198f67e9a609f5304a65。不同导出时间、环境元数据会改变摘要。
- 此项仅归档旧式，不恢复疲劳研究。旧式（4-2）下标层次及（5-5）叠加适用量在正文中用分步定义澄清。