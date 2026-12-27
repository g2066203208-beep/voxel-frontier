# 原构造荷载敏感性与适用范围

[单风对照与公式](wind_metrics/WIND_SECTION.md) · [核读文献与边界](wind_metrics/SOURCES.md) · [地震、风震及放大分解](hazard_metrics/HAZARD_METRICS.md) · [场址谱与双水平核查](code_basis/README.md)

本版冻结在[长时风 16 个原生结果](../phase1-wind48-baseline/README.md)时点。25 m/s 仅使用输入荷载，后续结构响应单列。停驻组合沿用更早的 15 条单风时程。附加的 40 m/s 风场正偏航解只用于正负偏航配对，不改写此前交叉表。

## 阅读方法

原生求解、线性重构、荷载统计分开计数。63 个地震条件采用 21 对记录，来自 14 个事件。运行风震 3×7 个基础配对。停驻 15×7 个基础配对，正反向与 3 个时移构成 630 个条件。方向加密属于同源诊断。不同观测对象的角度、取样间隔和空间覆盖按各自表格解释。

对数比与峰值归一化使不同量纲的相对变化可并列展示。结构需求仍给出工程量值、时刻和部位。分母为零或不同基态时不作直接排序。有限格点上的变化份额不表示地震概率或风震联合重现期。

[风效应独立复算包](wind_metrics/wind_metrics_replay.zip) · [地震与组合复核步骤](hazard_metrics/README.md) · [13 230 行停驻对照表](hazard_metrics/aligned/README.md) · [单风逐案索引](../phase1-wind48-baseline/cases48.csv)
