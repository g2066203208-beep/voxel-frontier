# 组会汇报　高耸混合塔筒的整体响应与钢混结合部传力

[组会 PPT](Seminar.pptx) · [组会 PDF](Seminar.pdf) · [逐页讲稿](Script.md) · [书面汇报 Word](Report.docx) · [书面汇报 PDF](Report.pdf) · [在线正文](Report.md)

[老师原意和论文依据](Scope.md) · [分项答复](Reply.md) · [会前预告草稿](Brief.md) · [学位论文 PDF](../paper/v15/print/Thesis.pdf) · [学位论文 Word](../paper/v15/print/Thesis.docx) · [Issue #52](https://github.com/g2066203208-beep/voxel-frontier/issues/52)

**后续进展**　[论文 V16](../paper/v16/README.md) 和 [更新答复](../paper/v16/Reply.md) 已补入额定单风相邻构件的线性分离结果、顶节初态分解和两类峰时的筋束弯矩对照。此处文件为 V15 汇报时的记录。

**核心研究问题**　高塔的整体响应能否代表钢混结合部各处的受力？选择局部构造改进后，需求如何在相邻构件之间变化？

|位置|研究证据|汇报页|书面页|
|---|---|---|---|
|研究对象与文献|传力路径、模型及同构型验证限制|2～4|1、4|
|风、地震与组合|重现期、时程比较、五档风与地震目标|5～8|2～3|
|高塔整体响应|八个观测环和 160 m 参考点|9|1|
|钢混结合部|两侧截面、钢塔底节、法兰、混凝土顶节、筋束|10～11|4～5|
|构造改进的效果|三类荷载、峰值选帧和时移复核|12～14|5～6|
|局限与补充对照|预压损伤、停驻外荷载和拟议安排|15～18|2、4、6|

如组会只有 10 分钟，建议主讲第 2、4、6～7、9～13、17、18 页。第 3 页供讨论文献时对照，第 5、8、14～16 页说明方法和局限。数据来源详见每页备注、[同刻原始表](../paper/v14/transfer14/events.csv)、[构造对照表](../rated/results/peaks.csv)及[停驻计算](../boundary15/parked/README.md)。

## 版本、检查与复现

本次从原始计算表和论文图件重新编写组会材料。没有重新求解已有工况，没有替换 V15 学位论文及工作室下载。旧 24 页版和 10 页回复已从当前交付撤下。旧版的原始发言编号仍依照[谈话索引](../briefing13/SOURCES.md)读取。历史说明中的汇报页码不适用于本版。最新汇报采用上表的页序。

1. [书面稿](Report.md)由 [make_report.py](make_report.py) 排版，导出 PDF 后运行 [verify_report.py](verify_report.py)。见 [Word 和 PDF 核查结果](report_check.json)。
2. [inputs.py](inputs.py)直接读取论文图件、原始 CSV 和论文源表，输出到指定的独立 D 盘构建目录。将 [seminar.mjs](seminar.mjs) 放在该构建目录，使用本次演示文稿工具环境的 Node.js、@oai/artifact-tool、PRESENTATION_SKILL 及 RUNTIME_PYTHON，语法检查后运行。把 latest.txt 指明的成品复制为 Seminar.pptx 并用 LibreOffice Impress 导出 PDF。运行 `python -B verify_slides.py <构建目录>` 核对幻灯片、备注、表值及原始云图摘要。见 [PPT 与 PDF 核查结果](slide_check.json)。
3. 论文和汇报中用词各有范围。峰值一律注明观测区域和时间窗，MPa 为 N/mm²，MN·m 为弯矩单位。所有计算均为研究条件下的数值结果，不能当作现场观测或安全签认。会议日期、另一位同学的进展及会后分工仍待确认。
