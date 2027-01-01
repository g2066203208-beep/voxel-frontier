# 2027年1月1日学术校阅稿版本记录

**V34** 对应[论文 Word](release/Thesis.docx)、[论文 PDF](release/Thesis.pdf)和[结构化正文](source/manuscript.json)。保留[上次稿件](../2026-12-31-hybrid-tower-v33/)及六章框架。第6.2节位于正文199—200页。学术判断与最终题名提交1月3日讨论。

## 本次增补

1. 第1章说明已有混合塔研究与本研究问题的区别。第2章保留实际模型与对照模型的差别。第3章按取值依据、统计尺度、设计组合和真实时程分开叙述。
2. 第4章增加不同振型对位移和弯矩的贡献、风震同刻合成、四处峰值时差和取时误差。第5章给出四种构造的同输入比较，追踪预压和动力应力变化，复核混凝土网格与绑定面设置。
3. 第6章归纳两项成果，明确哪些量可从计算读出，哪些工程判断还需要支承构造与场址资料。文件包含200个有来源索引的新增内容块，包括图、表和文字。
4. 论文定版后另作[地震事件等权和读数误差复算](../2027-01-01-record-validation/FINDINGS_CHECK.md)。补充记录注明统计权重，未覆盖正文中原有的按记录等权口径。

## 数据与图件

- [新增内容与证据对应](source/evidence/derived_blocks.csv) · [191个输入文件、大小和SHA-256](source/evidence/source_listing.csv) · [同版本计算目录](../2027-01-01-record-validation/)。输入相对路径从计算目录起算。
- [图件来源与页码](source/evidence/figures.csv) · [图件署名](source/evidence/illustrations.md) · [表格](source/evidence/tables.csv) · [公式](source/evidence/equations.csv) · [本版新增图表所用数据](source/series/)。
- [参考文献](source/evidence/bibliography.csv) · [引文位置](source/evidence/citations.csv) · [文献原文定位](source/evidence/passages.csv) · [规范](source/evidence/standards.csv)。133条书目与69条原文定位的含义不同，各条来源核读深度见索引。没有完成学校学位论文系统的相似度检测。
- [全目录校验值](SHA256SUMS.txt) · [逐页检查](quality/README.md) · [文件核验结果](quality/release_audit.json)。全文218个PDF页，正文至参考文献编号211页，71图、101表、122个Word原生公式。

## 独立核验

在本目录运行以下命令。第二个目录名与本版目录并列，需保留计算目录中清单指定的文件。核验脚本读取成稿和数据，不启动计算或修改原始输入。依赖Python和PyMuPDF。

```text
python -B paper/analysis/verify_book.py ../2027-01-01-record-validation
```

## 稿件来源与排版

本版继承的上一版正文JSON散列为 `b6cf805010497f651fa03b6fb3fdcdab940e9b149129231fc4e7c67ec239a56e`。生成脚本位于[正文及插图处理](paper/analysis/)和[排版](paper/print/)。[正文修订](paper/analysis/revise.py)读取上次稿件和同版本计算数据，[制图脚本](paper/analysis/plots.py)读取保存的数据系列及原生图件。Word使用原生表格、公式和书签。PDF由Writer导出后将对应图件替换为原始矢量图形。精确重排还需要相同的字体、排版环境和早期矢量底稿，已导出的文件可直接阅读。