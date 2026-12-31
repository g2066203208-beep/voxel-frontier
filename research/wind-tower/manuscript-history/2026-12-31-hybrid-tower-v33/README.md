# 风与地震荷载作用下钢—混凝土混合塔筒动力响应及结构性能研究

**2026年12月31日　学术校阅稿 V33.1**

[Word 正文](release/Thesis.docx) · [PDF 正文](release/Thesis.pdf) · [在线正文](source/manuscript.md) · [12月29日讨论记录、逐项回复和计划](../2026-12-31-joint-validation/DEC29.md)

## 这次讨论的三个重点

1. **怎样检验模型对高塔响应的预测能力？** 第2.5节分别列出原型复现、原塔、OpenFAST校准梁的计算条件。有效质量较大的振型与各条记录峰时贡献最大的振型并不完全相同。21对地震记录中，位移峰值时有19对以第1或第2阶贡献最大，绝对加速度峰值时有17对以第14、16或19阶贡献最大。见PDF第33—35、97—99页及[原生振型和按记录分解](../2026-12-31-joint-validation/MODES.md)。
2. **汇报第23页的最大应力在哪里？** 第5.4.1节、PDF第133—135页。会前算例在126 s的全板最大值均在内区。全板峰值降低6.21%，外区峰值升高6.19%。这个改型还联动改变了筋端位置与屈服输入。见[两区原生云图与同点分解](../2026-12-31-joint-validation/P23.md)。
3. **与已有研究相比，增加了哪些可以核查的成果？** 第4.6节检验截面弯矩和法兰应力的峰值遗漏。第5.4.8至5.4.10节对照混凝土顶节局部增厚后相邻法兰的应力变化。第6.2节、PDF第177—178页列出两项成果及比较条件。[三类荷载](../2026-12-31-joint-validation/THREE_LOADS.md) · [网格复核](../2026-12-31-joint-validation/WALL_MESH.md) · [应力交叉项](../2026-12-31-joint-validation/INTERACTION.md)

第3章说明正常风、极端风、地震记录及幅值的取值依据。表3-11区分设计组合、发生概率与动力分析中的输入。第4章保留沿高响应，核对塔顶、塔底及钢混连接区各自的控制时刻。

## 版本与复核

六章，PDF共188页，正文从文件第8页开始。共[61幅图](source/evidence/figures.csv)、[77张表](source/evidence/tables.csv)、[107条编号公式](source/evidence/equations.csv)、[127条参考文献](source/evidence/bibliography.csv)。Word保留可编辑表格和公式，PDF含30幅矢量图。详见[图件来源](source/evidence/illustrations.md)、[逐页检查和本地文字比对](quality/README.md)及[重建步骤](PUBLICATION.md)。

[原始V32稿](https://github.com/g2066203208-beep/voxel-frontier/tree/6f2d190434a652b4a2ca68ef72d0c3c71cf538b0/research/wind-tower/manuscript-history/2026-12-30-hybrid-tower/source)与[上一稿V33](https://github.com/g2066203208-beep/voxel-frontier/tree/f39cd2625bee6f8165a4d9a50023de0457430bc0/research/wind-tower/manuscript-history/2026-12-31-hybrid-tower-v33)可回查。本稿保存在研究分支，未替换线上论文工作室主版本。真实承托构造、混凝土绝对应力的网格收敛及构造调整在独立地震记录下的适用性仍需检验。本次逐阶分解沿用已有计算，未新增地震求解。
