# 校阅稿的重建与核验

将[原始稿目录](https://github.com/g2066203208-beep/voxel-frontier/tree/6f2d190434a652b4a2ca68ef72d0c3c71cf538b0/research/wind-tower/manuscript-history/2026-12-30-hybrid-tower)另存为 V32_print，将本目录另存为 V33，在两者共同的父目录中执行。原始分章文件的 SHA-256 为 `146579fadb782f878fa312786609eb01db2054ec6e531de9d5d54f877080ebda`，修订脚本先校验该值。版本间数据在 V33 下独立保存，复现时请使用新的副本。

排版使用 Windows 字体宋体、黑体、Times New Roman、Arial，配合 Python、python-docx、lxml、Pillow、numpy、resvg_py、PyMuPDF、reportlab、Pandoc 和 LibreOffice Writer。生成时使用 Pandoc 3.9 及 Writer 26.8.4.1。字体和排版软件版本变化可能导致分页差异。

```powershell
python -B V33/paper/analysis/plots.py
python -B V33/paper/analysis/revise.py V32_print/source/manuscript.json
python -B V33/paper/print/make_book.py V33/release/Thesis.docx V33/paper/print/page_cache.json
python -B V33/paper/print/render.py proof
```

比较 `proof/Thesis.pages.json` 与 `V33/paper/print/page_cache.json`。两者不同则先将新的页码表复制到副本的缓存位置，重新执行以上最后两步，核对页码稳定后执行下列命令。

```powershell
python -B V33/paper/print/vector_press.py proof/Thesis.pdf V32_print
python -B V33/paper/analysis/index_book.py V32_print proof
```

数据来源见[逐图说明](source/evidence/figures.csv)和[参考文献编号映射](source/evidence/renumbered_references.csv)。第2、4章新增振型与峰时贡献的原始字段、地面项及交叉校核见[逐阶复核](../2026-12-31-joint-validation/MODES.md)。第5章图5-8的分区与原始积分点见[第23页复核](../2026-12-31-joint-validation/P23.md)。以上步骤重建论文和图表，未调用求解器。

[版式参数](quality/artifact.md) · [交付文件摘要值](SHA256SUMS.txt) · [检查结果](quality/README.md)
