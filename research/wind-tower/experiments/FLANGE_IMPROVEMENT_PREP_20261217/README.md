# 第5.4节：局部变厚方案及最小原生读取

## 已实际准备的内容

从原始法兰、锚固约束、混凝土承压带和钢塔底壁几何建立对照。36个预应力锚固作用点半径1.750 m，承压带名义内半径1.985 m，径向投影偏置235 mm；内侧总应力控制点约2.121 m，外侧钢塔底壁节点半径2.445～2.484 m。该几何分析不把投影偏置直接当成未知支承反力的精确弯矩臂。

三组几何：
- G0：原100 mm法兰。
- G20：半径1.820～2.340 m内连续局部增厚，1.985～2.220 m为最大增厚20 mm的区段。
- G40：相同分布，最大增厚40 mm。

各组10368节点、6912 C3D8I及连通不变。底部承压面、144个锚固关联节点、外侧钢塔接口坐标逐点不变；原材料、Tie和预应力方程未修改。原法兰约8.848 t，G20/G40分别增加约0.776/1.552 t。改进效益尚未计算，20/40 mm是本文选择的几何敏感性幅值，不是参考文献的推荐尺寸。

这里保持315 MPa原始本构作单因素几何比较，不把100 mm厚板的材料名称/强度自动认定为120/140 mm制造厚板的产品性能。实际构造材料随总体路线确定；本包不是施工图或焊缝设计。

数据和部件：`research/wind-tower/manuscript-history/2026-12-17-flange-improvement-prep/`。`G*_flange_part.inp`为部件段，不是独立可提交的完整Job。

## 下一步只读两个已知控制截面

前一轮全法兰扫描和16条外缘路径已完成，不重复。为确定局部变厚是否针对正确机制，只需读取：

|ODB|已有控制帧|厚度列|原始S记录|
|---|---|---|---:|
|纯震EQ04|Gravity末帧、R4_EQ04_ONLY的28 s|1474—3778—6082|3单元×8积分点×2帧=48|
|风震组合|Gravity末帧、R4_WIND600_EQ04的57 s|1506—3810—6114|48|

共96条S记录。读取程序按单元调用getSubset，共12次应力子集调用，不读取全实例应力数组，不重新给大ODB做全文件哈希，不遍历3320万条结果。仍保留旧库存收据作为来源，记录本次路径、大小、修改时间、节点和连通核对。

在完整仓库目录结构下：

```powershell
abaqus python research/wind-tower/experiments/FLANGE_IMPROVEMENT_PREP_20261217/read_control_frames.py --case EQ04 --odb "实际已有纯震.odb" --out "新的内侧纯震输出目录"
abaqus python research/wind-tower/experiments/FLANGE_IMPROVEMENT_PREP_20261217/read_control_frames.py --case WIND600_EQ04 --odb "实际已有组合.odb" --out "新的内侧组合输出目录"
```

若已有这两个截面的兼容CSV，用`--history`代替`--odb`，直接在普通Python运行。已有12单元外缘CSV不含这些新控制列，不能拿外缘数值代替内侧控制点。

返回同点基态、扰动及重建六分量，4条路径/算例的分量及已有PEEQ等。字段未存储就如实标记，不插值制造历史。本机API版本差异作最小读取兼容修改即可；脚本语法、算术和有限读取范围已有合成测试，未声称runner运行过odbAccess。

## 对照输入已经可生成，不需另写几何程序

选定后续实际源模型后，可生成独立副本：

```powershell
python research/wind-tower/experiments/FLANGE_IMPROVEMENT_PREP_20261217/apply_variant.py --source "已确认的实际原模型.inp" --variant G20 --out "独立目录/G20.inp"
```

程序核验原法兰部件哈希，只替换该部件的节点几何；模型其余字节内容（统一换行后）完全保留。源法兰不同则应按实际模型更新参数，不套用错误节点。

本轮交接立即执行的是已有ODB的96条应力读取，不是自动启动G20/G40求解。Codex完成内侧分量判断后，按其总体技术路线选定实际原/改对照；局部子模型或原模型复算的选择不得把旧模态重建变为“非线性结果”。已有成果直接沿用。全部CSV/JSON、所用程序和结论提交现有研究分支并在Issue #52回复；用户不承担中转。

## 方法文献及其用途

1. Li et al., Engineering Structures 279 (2023) 115622，DOI 10.1016/j.engstruct.2023.115622：整体—局部两尺度表达；不移植其模型参数。
2. Wang et al., Mechanical Systems and Signal Processing 230 (2025) 112583，DOI 10.1016/j.ymssp.2025.112583：混塔精细分析及过渡构造改进；不把本文20/40 mm当成该文结论。
3. Abaqus 2025, About Submodeling：局部边界应远离关注区，局部刚度改变时考虑应力/位移驱动及整体控制性质。
   https://docs.software.vt.edu/abaqusv2025/English/SIMACAEANLRefMap/simaanl-c-submodeloverview.htm
4. 原第5.3.3节的Abaqus三维实体与应力线性化方法继续使用，不增加新的统一误差或零警告门槛。
