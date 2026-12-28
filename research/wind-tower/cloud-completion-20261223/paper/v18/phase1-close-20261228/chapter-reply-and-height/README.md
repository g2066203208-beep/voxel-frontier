# 从塔顶到交界的沿高响应与六章分节回复

按 12 月讨论 50:57 至 52:24 关于分章、分节说明做法和进度的意见，对[校阅稿第 4 版](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8136945080)全部 30 个二级和 56 个三级标题逐一核对。每节列出研究方法、目前证据、局限与本人拟定的时间。可由[节号、标题及正文段标识](section_86.csv)追查位置。时间与同学协作事项仍是安排，未代填完成事实。

[分章回复 Word](https://drive.google.com/file/d/1p2goWagfEXufnW2wApAvuhYSkpOF40po/view) · [11 页 PDF](https://drive.google.com/file/d/10mfO7IaSIetA9pXr3aYquYa1W08DDiXc/view) · [文件校验](section_output_check.json) · [第 13 版 28 页逐项核对](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-8137858371)

## 既有原生计算中的高塔特点

![D05 沿高响应](tower_D05_profile.png)

读取同一 A100 模型的 W_114、E_D05、WE_114_D05 三个原生动力步。风速 11.4 m/s，采用正常湍流，风后 30 s 起震。比较震后 104.995 s，按 0.25 s 及末帧取 421 帧。每步分别对 72 个取样环的水平相对位移与绝对加速度、143 个截面的水平弯矩增量取模后独立找峰，共 861 条记录。一个高程保留相邻两侧取样环。不是同一时刻的变形图。

- 最大环位移在 158 m 处。组合步为 2.063 m，峰时 93.50 s。
- 最大环绝对加速度在 123.5 m 处，组合步为 1.988 m/s²，峰时 89.00 s。相邻两个节点环同值，158 m 塔顶环为 0.971 m/s²。取样基于保存场，细时间步峰值可能不同。
- 法兰截面弯矩增量峰值在 112.05 m，87.594 MN·m，峰时 59.25 s。截面弯矩由应力积分近似得到，近底截面 0.455 m 处的截面弯矩与固定端支反力矩分别列示。三个指标峰时不同。
- 15 个独立抽查项与既有表中的塔顶位移、加速度及交界三个截面弯矩的数值和时间一致。使用既有求解及配套表，不另发起计算。

[全部时间和位置](D05_profiles.csv) · [控制环及截面](D05_controls.csv) · [交叉检查](D05_15checks.csv) · [源数据哈希](D05_sources.json) · [作图脚本](height_evidence.py)
