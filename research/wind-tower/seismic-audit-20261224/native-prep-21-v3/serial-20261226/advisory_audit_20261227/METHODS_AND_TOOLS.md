# 2026-12-27　论文研究方法和工具使用记录

## 本次使用

已检查当前环境的文档、PDF、Google Drive、插件管理、技能发现与技能编写工具。GitHub 用于读取版本、审查差异及回读提交。Consensus 用于文献检索和条目核查。授权 PDF 和期刊出版页面用于核原文。Abaqus 2025 本机命令及其 Python、Viewer 读取本机模型和数据库，NumPy、SciPy 和 pandas 做独立复核，Matplotlib 从核验过的数表出图。未找到专用的 Abaqus 连接器。计算、读图、论文编辑和在线部署分别记录完成状态。

查阅 [OpenAI 技能目录](https://github.com/openai/skills/tree/main/skills/.curated) 的 Jupyter Notebook 使用说明。目录接口当次访问受限，改用 GitHub 只读访问。为使无 Jupyter 的电脑也能复查，数值复核用有独立入口的 Python 文件。下表是已查阅的外部方法资料。它们不承担工程规范、同行评审结论或论文引文的作用。只查阅说明，不安装其插件、不执行外部仓库的命令。

|公开方法说明|落实到本研究的工作|
|---|---|
|[literature-review](https://github.com/K-Dense-AI/scientific-agent-skills/blob/e4e38c16181e688f379e7fbe287a9fae882b447d/skills/literature-review/SKILL.md) · 5178dce641|把检索词、检索位次、版本和原文位置分开存档|
|[scientific-critical-thinking](https://github.com/K-Dense-AI/scientific-agent-skills/blob/e4e38c16181e688f379e7fbe287a9fae882b447d/skills/scientific-critical-thinking/SKILL.md) · 2a2fc151b5|观察结果配套替代解释和反例。检验采样、阶数、构造及运行状态的混杂|
|[peer-review](https://github.com/K-Dense-AI/scientific-agent-skills/blob/e4e38c16181e688f379e7fbe287a9fae882b447d/skills/peer-review/SKILL.md) · d4f3c3e3b5|分别给出主要缺陷、补救证据和可以保留的结论|
|[citation-management](https://github.com/K-Dense-AI/scientific-agent-skills/blob/e4e38c16181e688f379e7fbe287a9fae882b447d/skills/citation-management/SKILL.md) · b63b589d4d|按论文标识去重，回到期刊与题名页核出版信息，学位论文标明表号和对象|
|[scientific-writing](https://github.com/K-Dense-AI/scientific-agent-skills/blob/e4e38c16181e688f379e7fbe287a9fae882b447d/skills/scientific-writing/SKILL.md) · 446993fcd4|每段先说问题和可检验结果，再谈机制与适用范围|
|[statistical-analysis](https://github.com/K-Dense-AI/scientific-agent-skills/blob/e4e38c16181e688f379e7fbe287a9fae882b447d/skills/statistical-analysis/SKILL.md) · 4ea7453a12|地震按事件与台站分层，偏航按种子配对，给中位数和逐条删减诊断|
|[scientific-visualization](https://github.com/K-Dense-AI/scientific-agent-skills/blob/e4e38c16181e688f379e7fbe287a9fae882b447d/skills/scientific-visualization/SKILL.md) · 44ea38c24f|标清输出间隔、单位、阈值性质和样本数。图表可追到绘图点|

项目内新增 [wt52-evidence-review](skills/wt52-evidence-review/SKILL.md)，采用官方 skill-creator 初始化并通过 quick_validate.py 结构检查。只保存到项目 D 盘和研究分支，无全局安装。使用 Python 标准库即可独立复核已发布 D05 数表。见[运行回执](skills/wt52-evidence-review/references/diagnostic_test.json)。脚本把同阶不同输出间隔、同输出间隔不同阶数、逐分量同刻叠加分别验证。六项内存故障注入均被拒绝。回执只涉及表格一致性。

## 定向检索

- 以钢混结合部 J、风震组合 W、现场模态 M 三组检索得到 50、50、10 个索引记录。按 Consensus paper ID 得 102 个不同标识，8 个跨组重复，单独读取 22 个索引详情。已对部分工作做原文核读，详情读取和全文阅读分开记录。不同语言和不同场合发表的相关成果仍可能使用同一数据源。此处不计算效应量合并结果。
- [检索词记录](search_terms.csv)含三组 Consensus 主题式及补充网络查询。网络检索用于定位原文、所引规范、算法资料与官方文档，未将搜索引擎返回量计入文献数。[命中清单](search_hits.csv)保存组内原位次、标识和去重关系，FETCHED 表示读取条目信息。仅对读取详情的条目记录题名。索引排序可随时间变化。此为定向评述，未进行双人独立筛选或穷尽检索。
- D 盘授权资料中按研究问题挑选 26 个 PDF 做页级检索。文献矩阵标注原文位置。对照优先级依次是同构造现场试验、同构造数值研究、相近构造机制与通用方法。试验与数值的适用性还取决于尺寸、约束与荷载是否相符。无直接证据的保留为待核项。正文不得仅凭题名、摘要或检索推荐断定破坏部位。
- 涉及国内标准全文授权、场地参数和业主资料时，公开目录只确认版本与范围。未经证实的数据不发布为设计值。未上传他人论文全文、原始讲话、受限时程、访问令牌或个人路径。
