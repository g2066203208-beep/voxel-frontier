# 梁宇 12 月讨论后工作汇报

2026 年 12 月 28 日。主讲第 1 至 24 页，第 25 至 46 页供讨论。保留原校版和原始仿真图。新增图按原始序列作图，云图在同一对照内采用相同色标。

[下载 PPTX](https://drive.google.com/file/d/1AyLfReUPc1k33RDuhWdkwHFBPTBnikEg/view)　[浏览 PDF](https://drive.google.com/file/d/1zCvdDywlz4s7rRFfNzqY83JghPijOG7h/view)　[逐页讲稿及证据](SPEAKER.md)　[33 项导师意见和回复](crosswalk.csv)　[86 项分节工作清单](sections.csv)

## 整塔和结合部的控制时刻

![四个部位同步取样](D05.png)

11.4 m/s 正常湍流与七度设防候选记录 D05 同步作用。风加载 30 s 后起震。钢塔底节和混凝土顶节在 59.25 s 达峰，法兰内区在 60.50 s 达峰。36 束筋合力在 134.00 s 达峰，波动范围仅 48.886 至 48.907 MN。各自的最大值用于选工况，同一帧的分量用于解释受力。时程图取 420 个等步长点。峰值搜索另计 134.995 s 的第 421 帧。

![三种加载的截面弯矩](moments.png)

![同一地震时刻的混凝土顶节](concrete.png)

## 两侧塔筒与过渡段

![原构造与 IR120 的十对动力结果](paired.png)

![70 m/s 稳态风下同一方向和载荷的两侧塔段](both_sides.png)

十对是原生动力计算。另列 70 m/s 静力步。IR120 同时改变内环板厚、筋端标高和屈服参数，不能将上述差异归为单一板厚的影响，不能据此预定改进顺序。

第 44 至 46 页对照[研究依据](../numerical-review/STAGE_DECISIONS.md)、[原方案第七项](../../advisor-report-20261226/02-research-approach.md#L29-L33)和已完成的独立对照。钢塔底部、过渡段与混凝土顶部的取样参考 [Zhang 等，图 7](https://www.mdpi.com/2075-5309/14/6/1740)，接触问题参考 [Dong 等，图 17 至 19](https://www.mdpi.com/2075-5309/15/20/3786)。现有记录支持条件性比较。场址长周期谱、规范适用性、停机过程与实际联合发生频率仍有待核实。109.2 m 节段接缝的接触结果和 112 m 承托面预压异常分列。

## 图表数据与校核

- [18 张可编辑图及来源](chart_index.csv)与[重建和检查脚本、图表原值、三步逐帧数据](source.zip)。其中 2 016 条运行风震为同一平衡态的线性重建条件。方差贡献率按条件等权计算，不能作为事件概率。
- 归档以原有 P14 和原科研目录为基础。脚本依次为 evidence.py、curves.py、revGraph.mjs p15g、meeting_wps.py、review.py p15g、edit15.mjs p15g。构建需要原有 P14 文件和本地运行环境，数据快照可单独核对。图片摘要与原稿对照，正文、页号、备注与 WPS 12 导出结果逐页核查。18 份内嵌工作簿逐数核验。在独立副本改动 18 个图表和 40 个表格单元格后重读。未做 Microsoft PowerPoint 实机兼容测试。
- PPTX SHA-256 `3b2aaf96474f8f8f24d93d2db36e14f4a2bf278723e82188b2ec112cc3a83257`，PDF SHA-256 `8832f3d2129a6b6edaa9fd0b7234baa75bee393d5de504a63bfe6fb77eaff255`。Drive 回读与 D 盘文件一致。未改变共享权限。

本次更新为已有结果复核及汇报，未增加求解工况。计划日期为拟定，未代老师确认。