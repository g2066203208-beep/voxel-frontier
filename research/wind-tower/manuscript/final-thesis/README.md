## 2026-12-06｜CH1-R20261206.2（第一章图件及分节更新）

- [新版第一章](chapters/01_绪论.md)；[四幅图的来源核验](CH1_FIGURE_SOURCE_AUDIT_20261206.md)；[装机统计SVG](figures/FIG1_WIND_CAPACITY_2015_2025_20261206.svg)与[数据CSV](figures/FIG1_WIND_CAPACITY_2015_2025_20261206.csv)；[新版技术路线SVG](figures/FIG1_RESEARCH_ROUTE_HORIZONTAL_20261206.svg)。
- 4幅图已进入正文源文件，其中2幅期刊原图以出版社地址嵌入，尚未离线归档。11月14日完整PDF/Word仍为历史稿；新版未装配、未部署。

## 2026-12-06｜CH1-R20261206.1 第一章学术修订（独立研究分支）

- [新版第一章正文](chapters/01_绪论.md)；[逐页修改及文献核查记录](CH1_PAGE_BY_PAGE_REVISION_20261206.md)；[完整旧章及地震专项方法归档](drafts/CH1_PRE_REVISION_SEISMIC_METHODS_20261206.md)；[研究技术路线图](figures/FIG1_RESEARCH_ROUTE_20261206.svg)。
- 第一章已重新组织为背景及意义、国内外研究现状、研究问题、主要研究内容及技术路线。纳入2026年12月3日新发表的混塔实测研究；引用编号46项均已登记，新增REF164–172。
- 下方186页Word/PDF为2026-11-14既有完整归档，并非此次更新后的全文。其余五章保持原样；尚未重新构建、逐页排版验收及部署在线工作室。绪论列出的研究任务不等同已完成物理结果。

## 2026-11-14 21:30后｜新版186页研究稿（替代下方185页历史状态）

- **当前唯一六章可编辑论文**：[Word](deliverables/20261114/DTU10MW_158m_CURRENT_six_chapter_research_20261114.docx)｜[PDF](deliverables/20261114/DTU10MW_158m_CURRENT_six_chapter_research_20261114.pdf)｜[源及页QA](deliverables/20261114/)。最新真正[构建Actions #43600833734](https://github.com/g2066203208-beep/voxel-frontier/actions/runs/43600833734)与[永久归档Actions #43601210801](https://github.com/g2066203208-beep/voxel-frontier/actions/runs/43601210801)均SUCCESS。六章Ch4新增2026-11-14原始疲劳循环身份核验：1574行ETM/2880行NTM的真实数据源准入及BF1/BF8互斥，非材料寿命。源提交`cf1c1573`，DOCX SHA256 `ec6af12b40f26163dbd45a83a430590c88aa6ae7fddd2dee9f2e37c73a5136a5`、5,265,685字节，47图/63表/812 OMML，PDF **186页**、10,033,981字节，自动0空白/0越界与表头横排验证通过；**尚非送审终稿**。
- 最新来源级疲劳[Node+Python CI #43601113995](https://github.com/g2066203208-beep/voxel-frontier/actions/runs/43601113995)真实成功：原始1574毛截面循环+2880名义应力统计、6种污染拒绝、Miner 13项合成拒绝/初态与BF分支互斥。**不得将来源级通过写成材料局部应力/20年寿命完成。** 下方185页说明只是上一版历史，原8/9/11月Word与前版均可在Git历史中恢复。

# 最终学位论文工作区 — ACTIVE

## 2026-11-14最新版可编辑研究稿（185页，非送审稿）

- [**当前六章可编辑Word**](deliverables/20261114/DTU10MW_158m_CURRENT_six_chapter_research_20261114.docx)｜[**PDF 185页表格修复阅读版**](deliverables/20261114/DTU10MW_158m_CURRENT_six_chapter_research_20261114.pdf)｜[**真实源SHA与排版QA收据**](deliverables/20261114/)。
- 最新真实视觉缺陷修复：原265页PDF存在表格纵向散列；在Word生成模板中定义Pandoc `Compact`样式并新增PDF表头横向坐标拒绝测试。更新后的[构建Actions #43593104348](https://github.com/g2066203208-beep/voxel-frontier/actions/runs/43593104348)与[永久归档Actions #43593614731](https://github.com/g2066203208-beep/voxel-frontier/actions/runs/43593614731)均完成SUCCESS（归档尝试2，第1次远端ref写入规则错误已保留记录），源提交`d1aeee95`，Word SHA256 `f668af5c7c8597bded6e9195835f853d4b786a5043e23cc1d0a9da2a523260b6`；185页PDF/47图/63表/812 OMML，自动页检0空白/0越界及明确横向表头位置PASS。旧265页二进制仍可在Git历史恢复，绝非当前现稿；人工全页/Word/GB/T 7714终审仍未完成。
- 原始2026-08/09/11三版Word仍原样保存在`../source-uploads/2026-11-13/original-docx/`，没有被覆盖。当前Word尚须全页人工排版、公式视觉、图题/引用GB/T 7714及物理结论复核；**不能作为已经通过正式送审的终稿**。


> **2026-11-14整体验收与版本区别**：[全链14项问题与修复记录](../../governance/RESEARCH_GLOBAL_AUDIT_20261114.md)。本目录六章Markdown是当前研究正文；11月13日193页Word是已保存的历史导师审阅版，**不是11月14日最新章节**。Ch2已将Codex真实BF1工程与T057 BF8候选分开，Ch3/Ch4四个原落于“排除Word”区的小节已归位；旧装配器固定SHA仍保留作历史故障追踪；现行动态SHA装配器已真实构建并归档185页表格修复版Word/PDF（见上方CI），仍待全页人工视觉和学术送审验收。

本目录是论文唯一正式正文工作区。

## 当前结构

正式正文仅有6章：

1. `chapters/01_绪论.md`
2. `chapters/02_研究对象_精细有限元模型与分层验证.md`
3. `chapters/03_场址风环境与整机随机风控制载荷.md`
4. `chapters/04_10MW混合塔架风致疲劳性能分析.md`
5. `chapters/05_疲劳控制参数敏感性与结构优化.md`
6. `chapters/06_结论与展望.md`

旧七章正文已移入：
`../../archive/manuscript-legacy-seven-chapter-20261005/`

## 必读顺序

- `00_STATUS.md`：当前事实快照；
- `00_WORKSPACE_MASTER.md`：唯一论文总控；
- `00_CHAPTER_EVIDENCE_MATRIX.tsv`：六章证据总表；
- `RUN_GAP_MATRIX.tsv`：仍缺哪些真实计算；
- `01_SOURCE_EVIDENCE_MATRIX_20261006.tsv` ～ `04_FATIGUE_PRIMARY_REFERENCE_MATRIX_20261006.tsv`，以及 `06_CONCLUSION_ACCEPTANCE_MATRIX_20261007.tsv`：逐章来源/门禁。

第4章另有：
- `04_FATIGUE_PRIMARY_REFERENCE_MATRIX_20261006.tsv`
- `04_FATIGUE_SOURCE_EVIDENCE_ATLAS_20261006.md`

## 本目录允许出现的内容

允许：
- 最终章节Markdown；
- 章节证据矩阵；
- 当前计算缺口；
- 图表计划；
- 最终装配入口；
- 引用完整性/方法证据表。

禁止：
- 原始PDF；
- Abaqus/OpenFAST大型结果；
- 一次性审计脚本；
- 已废止七章正文；
- 历史Simpack路线；
- 未核实的精确结果。

## 当前论文研究链

**可信T057/T070结构模型 → ERA5长期风 → TurbSim随机风 → OpenFAST/ROSCO整机随机载荷 → 控制区域局部应力 → 分材料rainflow/S-N/Miner → 长期damage → 疲劳控制参数敏感性/多目标优化 → 高保真复核 → 结论。**

载荷映射仍是方法环节，不独占一章；Ch5只做由Ch4真实疲劳控制机理驱动的敏感性与优化，不恢复旧七章“大而全”优化路线。

最终Word只从本目录6章和已经PASS的FIG/TAB/RUN装配。
