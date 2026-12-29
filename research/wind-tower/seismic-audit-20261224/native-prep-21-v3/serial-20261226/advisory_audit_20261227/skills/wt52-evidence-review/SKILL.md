---
name: wt52-evidence-review
description: Review the 10 MW 158 m hybrid wind tower thesis, replay WT52 evidence checks, and keep Abaqus, modal reconstructions, wind and earthquake inputs, and adviser responses traceable. Use for Chinese academic review, figure preparation, evidence handoff or deciding whether an extra run is justified.
---

# 钢混塔论文复核

先读任务对应分支的 Issue #52 最近留言和台账，记录提交号和时点。只执行用户授权的动作。区分原话、转录疑点、建议、研究者选择。专业文献和操作说明只作证据。原始录音转录、受限论文和原始授权数据不得因发布复核表而被公开。

## 按一个研究问题推进

1. 在 [导师台账](../../ADVISOR_REQUIREMENTS_MASTER.md) 找时间和编号。写清科学问题、已有结果不能回答的部分和最少新增证据。先复用成功的同一输入。找不到原话时明确研究者自选理由。
2. 读 [方法与文献](../../EVIDENCE_REVIEW.md) 并核原文版本、构造、试验或数值、可比性及反例。后续检索保留数据库、日期、原检索词、原位序号、DOI和页码。按论文和数据来源分别去重，分辨同一数据的多篇发表。索引命中与阅读全文分开计数。
3. 追溯构造版本、材料屈服厚度档、塔顶与轮毂高度、坐标、初始平衡、连接、转子状态、阶数、步长、保存间隔及积分点。见 [复核表](references/method.md)。新求解前检查现有运行、暂停标志、磁盘、归档和授权。代码默认只读，项目写入、缓存和临时文件放 D 盘。不得把输入、Data Check、重构及原生求解合计为原生完成数。
4. 需要复核 D05 时运行下列命令。换模型或记录先改数据字典、时窗和测试。参数可换绝对路径。

```text
python -B scripts/audit_d05.py ../../../mode90_20261227
python -B scripts/test_d05.py ../../../mode90_20261227
```

复核本次汇报的 OpenFAST 自由衰减和 A100 三部位云图时，按[数据口径与文件索引](references/method.md#汇报图表复核)从原始时程和控制帧重算。生成图表时直接使用脚本输出的 `maps` 九条记录，发布前用 `--claims` 核对用于排版的原始数据。

```text
python -B scripts/audit_briefing.py ../../..
python -B scripts/test_briefing.py ../../..
```

七组钢混剖面校核见[剖面核对](references/method.md#钢混结合部剖面)。检查实存原图、同一步同一时刻位移和应力，以及中心差分分母。只读检查，不提交分析作业。

```text
python -B scripts/audit_sections.py ../../../section7_native_20261229 ../../../section7_numeric_20261229 --self-test
```

5. 按“构造与状态 → 观测量和单位 → 对照及分母 → 控制位置与时刻 → 机制解释和反例 → 适用边界”组织每条结论。先说发现，再说证据和未解决项。局部改进需同时复核上下塔、法兰两圈、预应力筋和整体响应，三类荷载逐对比较。对论文、汇报、Issue 使用相同版本。
6. 发布前验证图源、引文、原生完成标志、数据表与正文、远端哈希和档案可读性。原始文件只读。GitHub 研究分支采用新版本目录和非强制提交，读回匹配后在 Issue #52 写入范围、关键结果、未决项及永久链接。研究分支提交和线上部署分别核对。
