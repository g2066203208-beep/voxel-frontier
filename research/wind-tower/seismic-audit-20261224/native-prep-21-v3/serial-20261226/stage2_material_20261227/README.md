# 结构参数复核与同几何材料对照

[第五章材料对照稿](material_effect.md) · [板厚方向应力复核](column_note.md) · [试算登记](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8097455406) · [Q355 三步基准](../operating_20261226/README.md) · [前序结构复核](../stage2_identification_20261226/README.md)

## 计算与判读

旧 N100 只计算预应力平衡和重力。本轮单独的 N100 具有独立六步输入与三种模态动力输出。旧模型不补记为动力完成。新作业基于公称 100 mm 钢板、理想弹塑性及给定屈服输入的同几何对照，使用 11.4 m/s 正常湍流和七度设防 D05 候选记录。A100 采用既有原生作业。没有新增 IR120、140 mm 或循环塑性计算。

法兰预压峰值等效塑性应变下降 37.08%。在共同的 48 个监测点中，组合内区控制点相同，初始应力升高，总等效应力从 354.80 增至 399.85 MPa，名义应力比从 1.126 降至 1.111。位移和应力增量在记录精度内几乎相同。对这个问题，名义应力比、绝对应力、预压塑性与动力增量须分别报告。

## 原生核验

- [输入身份](mat_input.json)与[旧试算归一核查](prior_input_check.json)。恢复三个动力场输出块、监测集合及材料定义后，与已计算的 A100 输入逐字节相同。旧平衡试算只用于检验初态。
- [原生记录](mat_evidence.json)显示 Abaqus 2025 原生 Data Check 及求解均完成，Standard 墙钟 161 s。14 条输入警告与同三步基准核对。包括转动惯量方向 1 条、二维厚度提示 1 条、结合部 Tie 网格 2 条、钢塔 Tie 调整 3 条、LE 改为 E 共 2 条、模态初速度解释 3 条、梁曲率 2 条。无分析警告、无错误。数值结束不消除钢侧网格及梁取向的物理限制。
- [独立复核](mat_audit.json)重读 17 个文件校验和，三步共 303 帧，64 个监测点在重合时刻的 116352 个应力分量与同一作业历史输出逐一相符。[原始包络](mat_peaks.csv)按场、48 点和 64 点分开。时程合成复核用有符号分量，初态仅计入一次。C65 为弹性模型，未输出混凝土损伤，未将缺项按零填充。
- [日志清单](list_logs.json)与[报告清单](list_report.json)共 3 个私有文件，[云端校验回执](archive_receipt.json)包含 SHA-256 与字节数。日志包分卷拼接后读取，报告包包含 4 个不同控制帧的全板增量张量及矢量图。生产 ODB 仍在 D 盘。未公开地震动原件、私人对话或本地许可信息。

## 复核入口

原生输入及日志用 [mat_deck.py](mat_deck.py)、[mat_run.ps1](mat_run.ps1)、[mat_read.py](mat_read.py) 和 [mat_check.py](mat_check.py)。只读结果对照用 [mat_compare.py](mat_compare.py)、[mat_review.py](mat_review.py) 和 [mat_figure.py](mat_figure.py)，依赖相邻目录对应版本的模型、输出与几何映射。既有成功作业无需重跑。板厚分解采用三个既有模型的共同厚度线，见 [column_analysis.py](column_analysis.py) 与 [相同物理列](column_same_line.csv)。没有据此作网格收敛、实际破坏或工程设计判定。
