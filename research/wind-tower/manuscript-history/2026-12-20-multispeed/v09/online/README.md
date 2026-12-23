# V31-R52-09 线上复核

[维度学位论文工作室](https://g2066203208-beep.github.io/voxel-frontier/thesis-studio/index.html#thesis) · [编辑器](https://g2066203208-beep.github.io/voxel-frontier/thesis-studio/manuscript-workbench.html) · [发布 PR #70](https://github.com/g2066203208-beep/voxel-frontier/pull/70) · [发布提交](https://github.com/g2066203208-beep/voxel-frontier/commit/6ec0844130715ab4b42d97f6236642701b8affde) · [对应研究记录](../../README.md) · [导师46项台账](../ADVISOR_REQUIREMENTS_MASTER.csv)

- [公开文件回读](published.json)以 6ec0844 为准。逐个下载工作室的 15 份发布文件，与上传前内容逐字节核对，包括新旧正文、图 4-17、5 份下载与页面脚本。新版正文 SHA-256 为 `c095582e09daf116f99e8b5ebed8f60dcfe7893a3d9623e9a9d2da4362afd7be`。印刷目录来自章节标题，网页目录另有文本条目。第 4.6.8 节的网页条目补齐后，重新生成的 Word 与印刷版本内部所有成员一致。旧版本下载路径保留。研究分支中的 Advisor.pdf 为幻灯预览，工作室中的 Advisor.pdf 为三页导师答复。
- [阅读器](browser.json)及[编辑器](editor.json)在浏览器中回读同一份内容。分别检查 4 种与 6 种宽度。阅读器显示 1,066 个区块、109 条正文章节和文献目录、88 幅图、79 张表、66 个公式、79 条参考文献。编辑器预览的图、表、公式数一致。屏幕较窄时部分表格可在各自区域内横向滚动。页面未整体溢出，未检出公式纵向截断。见[桌面](top.png)、[手机](phone.png)、[手机编辑器](editor-390.png)。
- [GitHub 主线检查](mainchecks.json)共 6 项均通过。文献库浏览器检查第一次在另一份 90 页参考论文加载状态为 100% 时超时。原代码重试通过，任务记录保留两次运行情况。未调整断言或跳过检查。
- 在隔离的浏览器环境中分别用 Python 运行 browsercheck.py 与 editor_receipt.py，参数为工作室根网址（末尾保留斜杠）和新的输出目录。复验脚本 live_readback.py 从发布候选目录 site/public/thesis-studio/ 比较各文件，用发布提交号作参数。浏览器检查只读，未保存在线编辑内容。
