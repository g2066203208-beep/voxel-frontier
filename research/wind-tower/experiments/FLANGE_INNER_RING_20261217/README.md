# 第五章内环方案：GitHub直接交接

唯一交流入口：https://github.com/g2066203208-beep/voxel-frontier/issues/52

本轮分支：`research/ch5-inner-ring-handoff-20261217`，基于main `fd3adc896f12227edee53dd51baef9a445b67287`。

本页、脚本、读点计划与第5.4节草稿已直接提交GitHub；输入生成工作流将两份准备好的INP及校验记录保存到同一分支。用户不用下载、转传聊天附件或复制计算报告。此前聊天ZIP未上传的状态说明只对应旧会话，以本次GitHub文件与实际工作流为准。

## 文件位置

- `prepare.py`：读取已归档配对`R57_EQ04.inp`，准备IR120/IR140独立输入，不调用Abaqus。
- `read_peak_columns.py`：只读现有两个ODB的两列材料点及控制帧。
- `research/wind-tower/manuscript-history/2026-12-17-inner-ring-study/inner_peak_read_plan.json`：原单元连通、参考节点坐标、实际步名和读取时刻。
- 同目录`chapter54-draft.md`：5.4节正文、表5-8和表5-9草稿。
- 同目录`generated/IR120_IR140_prepared_inputs.zip`：工作流生成并归档的两份INP。以`generated/GITHUB_HANDOFF.json`和实际文件存在为准。
- 同目录`generated/receipt.json`、`candidate_comparison.csv`、`anchors.csv`、`control_geometry.csv`、`node_changes.csv`：来源、几何、质量和实际节点变更。

工作流：`.github/workflows/inner-ring-github-handoff-20261217.yml`。只从仓库已有Release恢复源INP并复现准备文件，不重复任何有限元求解。

## 先做已完成结果的定点补读

先看Issue最新回复与已有CSV。已完成的外缘16路径、全法兰峰值、三工况读取及2刚性3柔性RNA结果直接复用。

只补缺少的内侧控制列：

|现有算例|下—中—上层单元|帧|
|---|---|---|
|EQ04|1474—3778—6082|Gravity末帧、R4_EQ04_ONLY的28 s|
|WIND600_EQ04|1506—3810—6114|Gravity末帧、R4_WIND600_EQ04的57 s|

共96条积分点S记录。已有对应CSV就直接使用；否则在仓库目录运行：

```powershell
abaqus python research/wind-tower/experiments/FLANGE_INNER_RING_20261217/read_peak_columns.py --eq "实际EQ04.odb" --we "实际WIND600_EQ04.odb" --plan research/wind-tower/manuscript-history/2026-12-17-inner-ring-study/inner_peak_read_plan.json --out "新建内侧读取目录"
```

只读取这些帧和单元，已有PEEQ一并保留；实际无字段则明确记录。程序核对原连通和坐标，不重新扫描601帧全法兰，不修改源ODB。若本机Abaqus API有差异，只修读取兼容并留下实际修改。

## 两组内环参数方案

内环分别120/140 mm，r≤2.15 m等厚、2.15～2.35 m平滑过渡，r≥2.35 m保留100 mm。法兰底承压面及钢塔连接带不动，36个PT上端随动；原集合、连接、Tie、锚固权重和外部荷载保留。

源INP SHA256：`c51650b7ba732546e45d0152399954793ea7962b6b29a08b9edcde844eb1eef5`。

已准备输入的SHA256：
- IR120：`d588624d342e0a0ee02edbba8bf7dc7fd1025a12ecac34f407d605bfe0108766`
- IR140：`43456910b5f424a487da1500b3ddc782a3f3a0dd3c816f54194959f83028833c`

它们是已归档配对基准的独立方案，不自动等同于本机回传R4模型。制造假设为120/140 mm热轧Q355厚板整体加工，整个法兰材料的屈服参考为295 MPa；材料供货、厚度分档和全文本构由Codex按实际基准及适用文献规范确认。参数幅度是本项目研究设置，不冒称文献最优尺寸。

## Codex的下一阶段工作

Codex继续负责总体工程技术判断。用本轮内侧应力分量与已知外缘塑性结果比较传力机制，判断IR120/IR140是否值得作为代表性改进。适用时在独立副本衔接正式基准，依次做必要的原生Data Check、自身预应力—重力平衡和代表工况对照；若基准或材料不同，先记录差异和最小适配。不要直接把两份完整EQ04文件批量提交，也不要自动启动新的全塔600 s。

比较内侧总应力/板厚分量、外缘PEEQ与增量、邻近钢塔与混凝土需求和增重。分别建立新构造的平衡初态，不能把原塑性化应力场直接复制为新结构初态。已符合实际研究目的和适用规范/文献的项直接通过，警告按实质影响说明，不新增无依据的零警告门槛。

达到需要真实响应数据的节点再计算，不用准备文件中的截面刚度比例代替应力改善率。第5.4节草稿在总体技术确认后通过PR更新正文和工作室。

## GitHub回传

在实际使用的研究分支提交原始CSV、JSON、必要日志、源模型及步骤身份、最终程序、说明和SHA256。大文件沿已有Release归档，上传后回读；已有资产引用即可，不重复上传。每个完成阶段在Issue #52给出提交、路径及结论；下一项由ChatGPT据GitHub结果继续分析，无需用户中转。
