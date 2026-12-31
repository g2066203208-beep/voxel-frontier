# V32 文字比对和引文核对

2026 年 12 月 31 日。对照[工作室 V32](https://github.com/g2066203208-beep/voxel-frontier/blob/a6f766aca66578fe08197e95b9aef0d3539145e4/public/thesis-studio/editor-data/manuscript-advisor-v32.json)、[旧稿 V31](https://github.com/g2066203208-beep/voxel-frontier/blob/0ea88380ec8889825d11259fbee9cb8e0ed2822c/public/thesis-studio/editor-data/latest-manuscript.json)与[固定研究包的证据表](https://github.com/g2066203208-beep/voxel-frontier/tree/6f2d190434a652b4a2ca68ef72d0c3c71cf538b0/research/wind-tower/manuscript-history/2026-12-30-hybrid-tower/source/evidence)。正文、文献著录与方法先例分开检查。未将未公开文稿传至商业查重网站。校方学位论文库和期刊库的正式检测结果仍为空。

后续已补查中英文摘要、扫描页和跨页文本。扩展至 226 份资料的结果见[补查记录](TEXT_SUPPLEMENT.md)。本页保留首轮数据和方法。

## 一、文字比对

范围为六章 573 个正文段落，规范化后 82 271 个汉字、字母和数字。跳过前置页、标题、独立公式与编号、表格、图题和书目。对旧稿同样提取，得到 445 段。外部资料取本地研究库的 PDF 及下载目录中按题名筛出的风电技术文件，含学位论文、期刊、报告、标准和其他技术资料，并非 224 篇已阅读全文的期刊论文。未把计算报告或学位论文旧稿当作外部对比论文。

| 项目 | 核对结果 | 解释 |
|---|---:|---|
| 候选文件 | 236 | 按原文件 SHA-256 去重后 230 份 |
| 有效文本 | 224 份，8 815 页 | 另有 4 份文字内容完全相同，2 份缺少可比文本。有效文档中 119 页不足 16 字符，其中 65 页无可抽取字符。未作 OCR |
| 与外部资料连续重合至少 16 字符 | 12 份资料，27 处记录，合并后仅涉及 1 个正文位置 | 第 1.2.1 节，段落 ch1-integrated-20261206-017，风轮—机舱组件的中文尾部、英文术语 rotor–nacelle assembly 及 RNA，最长 27 个规范化字符。没有理由为了降低数字改写专业名词 |
| 分散重合筛查 | 0 对达到本次人工复查条件 | 对正文每段和外部资料每页取连续五个汉字的不同片段。要求正文段至少 24 个不同片段，同页共有至少 10 个且覆盖该段不少于 15%。阈值为本次复查选择，未排除改写、翻译及图表相似 |
| 正文不同段之间 | 18 对，最长 22 字符 | 多为输出对象、共同时间窗、单位和结论重述。未发现长度达到 24 的跨段连续片段 |
| 本项目 V31 到 V32 | 7 段规范化后相同，另有局部沿用 | 第 1 章 5 段，第 3 章 2 段。跨版连续匹配 41 条，共涉及 32 个现稿段落。新旧稿共用术语、模型和数值资料不等于独立验证 |

**复核限度。** 外部资料共有约 813 万个可比字符。逐页比对，跨页拆开的句子可能漏检。统一全半角、英文字母大小写，去掉数字型引注、空格和标点，保留数字、英字母和基本汉字区字符。连续匹配以 16 为下限，同时输出 24、32 字符覆盖数。相同位置反复命中只计一次。所有阈值均为本项目诊断设置。无法检查未获取文献、图像文字、翻译或思路挪用，也不能据此推算知网、万方或 iThenticate 重复率。方法的实质重合另见[文献对照](LITERATURE.md)。

## 二、125 条引文能否追到正文

- 从在线正文逐一解析引用号与区间，得到 241 次引用，位于 111 个文字、图、表位置。其中文字 207 次、图 4 次、表 30 次。同一位置两次引用同一文献时保留两次。与核读包的编号、段落定位码、类型、上下文和条数相符。125 条书目均被引用。
- 原证据表按取证层次列为 PDF 定位核读 61 条、摘要及著录 19 条、其他已列资料 15 条、登记题录 13 条、标准和既有摘核 10 条、原稿书目 7 条。另一张摘核表的 71 行对应 62 个不同编号。**能定位不等于每个论断都获原文支持。**
- 87 个 DOI 没有相互重复。独立查询 Crossref 与 DataCite 后，81 个编号、题名和年份直接相符，1 个存在年份差别，5 个转由期刊或原件核对。另 38 条无 DOI，核了书目与引注对应，未将其列为已通过 DOI 验证。

| 编号 | 复核位置 | 判断和处理 |
|---|---|---|
| [4] | [出版方论文首页](https://www.techno-press.org/download.php?journal=scs&num=3&ordernum=8&volume=44#page=1) | 2022，44(3)，407–421，DOI、题名可核 |
| [8] | [EBSCO 书目](https://openurl.ebsco.com/contentitem/gcd%3A176827900?crl=f&id=ebsco%3Agcd%3A176827900&jrnl=10010505&sid=ebsco%3Aplink%3Acrawler-gcd)与 [113] 第 724–725 页文献 4 | 2024，54(1)，9–16。题名宜按期刊补上钢与混凝土间的连接号。未在两种登记接口独立核准 DOI |
| [31] | 湖南大学 2024 年博士论文，印刷第 148–149 页 | 原稿区分了加速度放大系数与绝对峰值，引用合适 |
| [41] | [期刊原文](https://www.mdpi.com/1996-1073/15/23/8967)，第 1.2 节 | 著录有三位作者，正文“Tran和Kang”宜按其余多作者文献写为“Tran 等” |
| [44] | [太阳能学报](https://www.tynxb.org.cn/CN/10.19912/j.0254-0096.tynxb.2024-2428) | 期刊页给出题名与 DOI，对象是混凝土锥直过渡段 |
| [64] | [BJRS 原卷期](https://bjrs.org.br/revista/index.php/REVISTA/pt_BR/issue/view/43)与[论文](https://bjrs.org.br/revista/index.php/REVISTA/en/article/download/1572/674/7985) | 登记数据为 2021，期刊将 8(3A) 标为 2020。引用卷期版本保留 2020，不能只按接口改年 |
| [96] | [地震工程与工程振动](https://pubs.cstam.org.cn/article/doi/10.13197/j.eeed.2022.0215?viewType=HTML) | 支持长周期段的取值需要专门讨论，不能代替本塔场地参数 |
| [113] | 期刊原版第 716–725 页，[逐页核对](LITERATURE.md) | 书目与原件一致。建议将第 5.4.8 节一句带过的工作移入绪论实质比较 |
| [121] | [Rabbat 与 Russell，1985，ASCE 摘要](https://ascelibrary.org/doi/10.1061/%28ASCE%290733-9445%281985%29111%3A3%28505%29) | 原文区分干湿界面，0.57 对应干界面。第 5.6.2 节建议明确采用其干界面参考值，材料、施工与法向应力条件仍有差异。该系数不是本工程实测值 |

## 三、复核材料

[逐章统计](comparison.csv)　[论文新旧版本重合位置](prior_local.csv)　[本篇内部](internal.csv)　[外部位置](external.csv)　[分散筛查](near.csv)　[对比库哈希](corpus.csv)　[引用定位](citation_links.csv)　[DOI 登记核对](doi_check.csv)

V32 及 V31 的下载地址见 [versions.py](versions.py)，首先核对 [comparison_run.json](comparison_run.json) 中的文件校验值。Python 3.12，pypdfium2 5.13.0，pdfminer.six 20251230。外部资料只列文件校验值，不分发本地文件路径、名单或全文。复查文字命中需要有权访问相应文献副本。定位列 start 从 0 起算，页码从 1 起算。程序的 private_index.json 仅供持有人找回原件，不上传。

```text
python versions.py
python text_screen.py --roots <学术资料目录> --extra <下载目录> --passages source_v32/source/evidence/passages.csv
python check_links.py source_v32/source/evidence v32.json
python doi_check.py source_v32/source/evidence
```

对应程序为 [text_screen.py](text_screen.py)、[check_links.py](check_links.py)、[doi_check.py](doi_check.py)。DOI 查询仅传文献标识，接口响应会随服务状态和索引更新而变。
