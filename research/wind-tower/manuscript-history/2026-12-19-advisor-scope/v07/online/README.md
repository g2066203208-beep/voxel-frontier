# 维度学位论文工作室发布核对

[在线论文](https://g2066203208-beep.github.io/voxel-frontier/thesis-studio/index.html#thesis)　[正文编辑器](https://g2066203208-beep.github.io/voxel-frontier/thesis-studio/manuscript-workbench.html)　[本版论文与五份成品](../README.md)　[会前答复、进度、议程及逐条答复合订本](../meeting/Briefing.pdf)　[唯一交流入口](https://github.com/g2066203208-beep/voxel-frontier/issues/52)

2026 年 12 月 19 日 · V31-R52-07 · 匿名审阅稿

## 版本对应

[研究稿 d177a25](https://github.com/g2066203208-beep/voxel-frontier/blob/d177a25d4d23166433337313b53ec779eac86021/research/wind-tower/manuscript-history/2026-12-19-advisor-scope/v07/README.md) 的正文、Word、PDF、汇报稿和两份逐项答复已从 GitHub 逐一下载，6 个文件的 SHA-256 与本地匹配，见 [github_readback.json](github_readback.json)。[PR #68](https://github.com/g2066203208-beep/voxel-frontier/pull/68) 含 16 项路径。发布前核对上版主分支，合入后 [main a43c622](https://github.com/g2066203208-beep/voxel-frontier/commit/a43c622488c1b210f408b908fd3ad7ca33894b55) 的文件树与[候选版本](candidate.json)相同。保留 06 版原始下载及编辑源归档。会议合订本在研究分支单列。

## 在线复核

- [9 个入口和版本文件](routes.json)逐字节比对，包含阅读器、编辑器、状态清单、两个正文入口、旧稿归档及对应脚本。当前编辑源 SHA-256 为 `16dee5b05d744707db1db5a338eb18cea3ae0bdb2aa5cbdcba2d66c50ce3f350`。
- [正式网址 93 项资源](readback.json)与[逐项指纹](expected.json)比对。1 份正文、87 幅图、5 份下载均通过。图 2-4 仅对原 SVG 中 4 个标签重新排版，几何图元及文字内容核对不变。图 1-2 和图 1-3 两幅引文图沿用原 Word 镜像。
- [实际阅读器检查](browser.json)包括六章 1,045 个区块、87 幅图、77 张表、66 个公式、78 条文献和 110 个目录入口。图像替代文字优先采用当前图题，核对 87 幅图均匹配。四档视口下没有整页横向溢出或公式垂直截断。窄屏长式和宽表可在区域内横向查看。
- [实际编辑器检查](editor.json)包括预览、版本指纹、题名和第 5 章文本，采用 320 至 1,440 像素的六种视口宽度。测试在独立临时浏览器环境执行。固定下载版对应已发布稿件，不包含个人未发布编辑。
- [PR 三项检查](prchecks.json)均通过。主站部署、编辑、重载及用户界面流程见[主站任务记录](mainchecks.json)。六项任务最终均通过。学术界面检查首次运行报出 PDF.js 的 Worker was terminated，在同一提交重新运行后通过，未改脚本或降低检查标准。尚不能断言切换历史 PDF 时不会偶发此错误。

[桌面阅读器](top.png)　[手机阅读器](phone.png)　[手机编辑器](editor-390.png)

## 复核程序

用 `python verify_site.py https://g2066203208-beep.github.io/voxel-frontier/thesis-studio/ --all-local --readback github_readback.json -o readback.json` 检查发布资产。对同一网址运行 [browsercheck.py](browsercheck.py) 和 [editor_receipt.py](editor_receipt.py)，第二参数为截图和检测结果目录。程序使用临时 Edge 无头环境。发布时的 [verify_routes.py](verify_routes.py) 在候选站点根目录对照 public/thesis-studio 下的文件。

本次会议合订本首页列出同刻弯矩及逐帧应力比的补充结果，第二页为拟议会期、交付节点和个人分工，附录为本版原 9 页答复。11 页合订前后渲染一致。GitHub 发布不等于已发讨论群，尚无人确认具体会期。
