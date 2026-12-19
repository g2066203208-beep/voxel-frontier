# V31-R52-06 论文工作室上线验收

[线上全文](https://g2066203208-beep.github.io/voxel-frontier/thesis-studio/index.html#thesis) · [在线编辑](https://g2066203208-beep.github.io/voxel-frontier/thesis-studio/manuscript-workbench.html) · [排印稿 PDF](https://g2066203208-beep.github.io/voxel-frontier/thesis-studio/downloads/V31-R52-06/Thesis.pdf) · [GitHub 唯一交流入口](https://github.com/g2066203208-beep/voxel-frontier/issues/52)

2026 年 12 月 19 日。[发布 PR #67](https://github.com/g2066203208-beep/voxel-frontier/pull/67) 只将审阅稿及其显示、编辑、下载和检查程序同步到 [主站 a85a5e1](https://github.com/g2066203208-beep/voxel-frontier/commit/a85a5e106bef61ccdaab2568b0ba2d7c56a824b0)。主站文件树与核对过的发布候选相同。对原 main 的 42 项路径逐一核对，无旧文件删除。保留原始科研数据与计算状态，未运行新的求解作业。论文仍为匿名审阅稿，签批与正式送审状态不变。

## 入口和版本

- [开工回执](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-7859101180) · [发布候选](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-7859430305) · [主站合入](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-7859537033)。此前线上正文为 925 个区块，摘要、三类作用沿高比较、前四阶图和新下载未同步。线上编辑源、latest-manuscript.json 入口及[研究稿](../github_readback.json)现均为 1,045 个区块，SHA-256 为 `8186fe8fa24cd090156bcac51cc478a84f2fb7636a6ef547dd458749791e59c1`。旧 latest 文件原字节另存[历史目录](https://github.com/g2066203208-beep/voxel-frontier/blob/a85a5e106bef61ccdaab2568b0ba2d7c56a824b0/public/thesis-studio/editor-data/archives/chapter3-20261121.json)。
- 首页显示当前论文题名与入口。历史七章、旧疲劳稿、前期逐章审查和旧下载收进历史区或标为历史版本。阅读器保留原六章切换。在编辑器中，旧稿本地备份按源文件指纹区分。个人编辑可保存本机、导出备份与离线 HTML，固定 Word 与 PDF 下载件始终对应已核验的 GitHub 发布稿。
- 网站补入正文引用的 21 幅图。2 幅外部文献图由已有 Word 提取，未另行绘图。图 1-2 以同一裁切参数显示，点击可看原件。出处与许可随题注保留。[图件指纹清单](expected.json)中 85 幅按原 Git 对象核对，2 幅按 [Word 嵌入图指纹](../print/source_to_print.json)核对。

## 线上检查

|检查|结果与证据|
|---|---|
|正式网址 HTTP|[回下载清单](pages_readback.json)含 1 份正文、87 幅图、5 份成品，合计 93 项。98 次 HTTP 请求，5 项经重试后全部通过。两份 Word、两份 PDF 及 15 页 PPT 与 235a21d 的长度和 SHA-256 一致。|
|阅读器|[Edge 实测](browser.json)中 1,045 个区块标识唯一，6 章、87 图、77 表、66 式、78 条文献完整，未出现失败图和公式渲染错误。两个摘要及 108 个层级标题可跳转。320、390、820、1,440 px 宽度下未见整页横向溢出或公式纵向截断。长公式和宽表在区域内横向滚动。另实测跳转第三章、4.6.7、文献、历史六章再返回当前稿，保留全部区块。|
|编辑器|[预览与题名](editor.json)检查 320、390、652、736、990、1,440 px 宽度，原题均按语义三行显示。GitHub Actions [在线编辑测试](https://github.com/g2066203208-beep/voxel-frontier/actions/runs/50433829562) 的 [14 项结果](editor-actions.json)覆盖版本、摘要封面、实时预览、保存、重载、快照、章节定位及导出，测试只动一次性浏览器环境。|
|离线与打印|本地浏览器另验 30,592,184 字节的离线 HTML。断网重开，87 图、77 表、66 式，0 张缺图，0 个公式错误，公式字体可用。浏览器阅读模式自适应宽度。分页、行距、字号、题注与式号以[151 页 WPS 排印稿及 9 页答复的检查记录](../print/PRINT_REVIEW.md)为准。|
|自动化|[部署](https://github.com/g2066203208-beep/voxel-frontier/actions/runs/50433829557)、[站点构建](https://github.com/g2066203208-beep/voxel-frontier/actions/runs/50433829580)、[研究目录](https://github.com/g2066203208-beep/voxel-frontier/actions/runs/50433829572)、[资料库](https://github.com/g2066203208-beep/voxel-frontier/actions/runs/50433829650)、[学术界面浏览器检查](https://github.com/g2066203208-beep/voxel-frontier/actions/runs/50434309699)均成功。|

[桌面全文](top.png) · [手机全文](phone.png) · [手机编辑器](editor-390.png) · [公式](390-0.png) · [三线表](1440-1.png) · [第 4.6.7 节](1440-2.png)

## 限制与维护

本次部署成功。[部署任务日志](https://github.com/g2066203208-beep/voxel-frontier/actions/runs/50433829557/job/155614688594) 对 1,803,469,657 字节的站点包发出 1 GB 超限警告。上一部署已经有同类告警。[主站 public 目录统计](public-size.json)按未压缩 Git 文件对象计算，和网站压缩包口径不同。主要体量来自历年下载、模型归档和风场图件。须保留科研原件，未为减小部署包删除档案。后续若调整发布范围，优先将历史大文件转至可持久读取的 GitHub 存储，同时核查旧网址和引用。手机检查基于浏览器模拟视口，未进行实体打印或逐种手机系统试验。

## 复核程序

在此目录的可写副本运行。文件核验使用 Python 3.11 及 Pillow。界面测试另需 Playwright 与 Microsoft Edge，运行于独立无头浏览器。站点网址以斜杠结尾。输出目录单独指定，避免覆盖归档。

~~~powershell
$base = 'https://g2066203208-beep.github.io/voxel-frontier/thesis-studio/'
python verify_site.py $base --all-local -o new-readback.json
python browsercheck.py $base new-review
python editor_receipt.py $base new-review
python extra_check.py $base
~~~

[原始指纹生成程序](build_expected.py)从含 235a21d 的 Git 仓库、研究分支的 github_readback.json 和主站 public/thesis-studio 目录生成 expected.json。线上比对直接使用已冻结值。各时点网络返回可能变化，后续版本上线时须按对应版本更新预期数据。
