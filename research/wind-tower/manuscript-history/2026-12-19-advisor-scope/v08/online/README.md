# V31-R52-08 工作室发布复验

[论文阅读器](https://g2066203208-beep.github.io/voxel-frontier/thesis-studio/index.html#thesis) · [在线编辑器](https://g2066203208-beep.github.io/voxel-frontier/thesis-studio/manuscript-workbench.html) · [研究归档](https://github.com/g2066203208-beep/voxel-frontier/blob/ccb72348544e2dd3bb34187df6e80ae150199cda/research/wind-tower/manuscript-history/2026-12-19-advisor-scope/v08/README.md) · [工作室 PR #69](https://github.com/g2066203208-beep/voxel-frontier/pull/69) · [发布提交](https://github.com/g2066203208-beep/voxel-frontier/commit/be755ca0f602c4e2867dd74ec60de600f39b7039)

## 交付件

[153 页 PDF](https://g2066203208-beep.github.io/voxel-frontier/thesis-studio/downloads/V31-R52-08/Thesis.pdf) · [Word](https://g2066203208-beep.github.io/voxel-frontier/thesis-studio/downloads/V31-R52-08/Thesis.docx) · [15 页汇报 PPT](https://g2066203208-beep.github.io/voxel-frontier/thesis-studio/downloads/V31-R52-08/Advisor.pptx) · [逐项回复 PDF](https://g2066203208-beep.github.io/voxel-frontier/thesis-studio/downloads/V31-R52-08/Advisor.pdf) · [逐项回复 Word](https://g2066203208-beep.github.io/voxel-frontier/thesis-studio/downloads/V31-R52-08/Advisor.docx) · [11 页会前合订本](../meeting/Briefing.pdf) · [答辩十问与原页](../meeting/DEFENSE.md)

## 版本及校验

1. 研究快照 ccb7234 的 64 个文件与 GitHub 树逐项一致。编辑源及五个交付文件从 GitHub 文件对象[逐一回下载](github_readback.json)，再与本地 SHA-256 及长度核对。正文指纹为 `cfa8a08c13ad154fb6b2f98ecfd06011abfb08ea17a242da072ff51bb1ad837a`。
2. [线上版本](candidate.json)只变更 15 个路径。两份编辑源内容一致，旧版正文完整保存为 [V31-R52-07.json](https://g2066203208-beep.github.io/voxel-frontier/thesis-studio/editor-data/archives/V31-R52-07.json)，旧版下载目录及原始图件保留。合并前 [3 项检查](prchecks.json)、合并后 [6 项检查](mainchecks.json) 均通过。
3. 部署后对 [9 个站点路径](routes.json)逐字节核对，包括版本说明、两份编辑源、上一版快照和阅读与编辑页面及其脚本。[公开站点下载核验](readback.json)共 93 项，含编辑源、5 个交付件及 87 幅图片。含重试共 97 次请求，全部通过。核对表见 [expected.json](expected.json)。
4. [阅读器](browser.json)在 1440、390、320、820 像素宽度下显示 6 章、1050 个唯一内容块、87 幅图、78 张表、66 个公式和 79 条文献，目录 110 项。无图像加载错误、图注替代文字不一致、整页横向溢出或公式裁切。宽表在容器内滚动。[编辑器预览](editor.json)六章数、图、表、公式数一致。截图见[桌面](top.png)、[手机](phone.png)和[编辑器](editor-390.png)。
5. [答辩材料校验](../print/defense_check.json)将 10 个问题的 14 处 PDF 原页链接与页内关键词核对。参考文献按正文和表内的首次引用顺序核对，1 至 79 连续。会前材料 11 页与两份来源 PDF 逐页渲染相同。答辩提示与导师原话分开存放。

## 复查

可运行 `python verify_site.py https://g2066203208-beep.github.io/voxel-frontier/thesis-studio/ --all-local --readback github_readback.json -o check.json`。使用 Edge 无头环境运行 [browsercheck.py](browsercheck.py) 和 [editor_receipt.py](editor_receipt.py)，参数为工作室网址和输出目录。[verify_routes.py](verify_routes.py) 以发布时的候选站点目录作本地参照。若以后网站继续更新，以本版固定提交及归档文件为准。

本次交付为师生审阅稿。高阶外部依据、地震谱和加速度覆盖边界见[答辩十问](../meeting/DEFENSE.md)。会期仍为建议，未向讨论群发送消息。
