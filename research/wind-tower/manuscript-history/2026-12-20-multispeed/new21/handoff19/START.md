# 换机接续｜112 m 钢混结合部

接手时先读 [Issue #52 最后几条留言](https://github.com/g2066203208-beep/voxel-frontier/issues/52)，确认研究分支 `research/advisor-scope-20261219` 最新提交。不要拿 main、老白皮书或旧电脑缓存覆盖现有研究。按用户要求，只在 D 盘工作，所有研究数据和脚本提交研究分支，每阶段回帖只用 #52。不要公开上传完整私聊、密码或许可证。无 GitHub 写权限时不能声称已回帖。不要向老师群代发。

## 先做什么

1. 本包在新目录解压，保留原件。先查看 `Evidence/Joint112.pdf` 和 `Evidence/equilibria.csv`。用 Windows PowerShell 阅读并运行本目录 `verify.ps1`，只读校验 SHA-256、行数和两个差值。系统不能运行脚本时，直接用 Get-FileHash 核对 SHA256.csv。包内无需安装 Python、Git、Office 或 Abaqus。包内 Paper 的 Markdown 保留原仓库相对链接，在线资料见下方固定版本。
2. **优先完成论文修订。** [V16 论文 PDF](https://github.com/g2066203208-beep/voxel-frontier/blob/618d8e44622a3f34ffcb162c5fd66b773e7daf9b/research/wind-tower/manuscript-history/2026-12-20-multispeed/new21/paper/v16/print/Thesis.pdf) 第 152、153、164、166 页与 [Word](https://github.com/g2066203208-beep/voxel-frontier/blob/618d8e44622a3f34ffcb162c5fd66b773e7daf9b/research/wind-tower/manuscript-history/2026-12-20-multispeed/new21/paper/v16/print/Thesis.docx?raw=true)、[编辑源](https://github.com/g2066203208-beep/voxel-frontier/blob/618d8e44622a3f34ffcb162c5fd66b773e7daf9b/research/wind-tower/manuscript-history/2026-12-20-multispeed/new21/paper/v16/manuscript-advisor-v31.json) 配套。V16 之后的 [4 项局部静力对照](https://github.com/g2066203208-beep/voxel-frontier/blob/618d8e44622a3f34ffcb162c5fd66b773e7daf9b/research/wind-tower/manuscript-history/2026-12-20-multispeed/new21/interface18/README.md) 尚未并入正文。结合第五章 5.4.5、5.5、5.6 和第六章修订，保留 V16。按 [原话台账](https://github.com/g2066203208-beep/voxel-frontier/blob/618d8e44622a3f34ffcb162c5fd66b773e7daf9b/research/wind-tower/manuscript-history/2026-12-20-multispeed/new21/paper/v16/ITEMS.csv)、[23 项答复](https://github.com/g2066203208-beep/voxel-frontier/blob/618d8e44622a3f34ffcb162c5fd66b773e7daf9b/research/wind-tower/manuscript-history/2026-12-20-multispeed/new21/paper/v16/Reply.md)、[原话出处](https://github.com/g2066203208-beep/voxel-frontier/blob/618d8e44622a3f34ffcb162c5fd66b773e7daf9b/research/wind-tower/manuscript-history/2026-12-20-multispeed/new21/briefing13/SOURCES.md)、[导师任务书](https://github.com/g2066203208-beep/voxel-frontier/blob/255a8f9c5ab4187ac61144dfd511aadcf413a33a/research/wind-tower/governance/ADVISOR_SCOPE_RESET_20261219.md) 验收。完整《AI总结.docx》未公开。未见原件时不得写成已重读全文。更新汇报要反映 V16 补齐的 W11，旧汇报只到 V15。
3. **研究主线**为 158 m 混合塔在单风、单震及风与地震组合作用下的沿高响应与钢混结合部传力。结合部包括钢塔底节、过渡法兰、界面、顶节混凝土和筋束。法兰厚度是改进变量。正文不做疲劳。继承原有七项和后续可靠计算。未解决的整机高阶模态外部验证、地震短周期谱差和实际连接条件应保留。先回答老师哪句话、科学问题、已有证据缺口和最小补充，再决定是否需要新增求解。

## 本轮必须继承的结论

P 是预压平衡末态，G 是自重末态。A 和 A120 是父模型。B100/B120 是以混凝土作从面的局部模型，R100/R120 是交换主从面后的局部模型。这些短名仅在 interface18 内有效。4 个 Abaqus/Standard 2025 作业，各有两个静力步，均收敛。重力末态 138 号单元的外层轴向拉应力，B 组从 6.0733285 降至 5.5567525 MPa，R 组从 5.2731865 降至 4.916872 MPa。加厚降幅分别为 0.516576 和 0.3563145 MPa。31.0% 指这两个降幅之间的相对差异。V16 的 74.51%～90.03% 仅适用于原网格与原绑定顺序。两组均采用绑定，不能证明真实开闭、抗滑、开裂或承载力。上面两步没有施加风或地震。

## 仅在确有必要做跨软件核对时使用 ANSYS

先确认安装的产品、版本及许可。起点是 `INP/B100.inp`，不要把 interface17 的空装配当成完整作业。先核对导入日志和单位，保留源文件。若只有 Fluent 或无结构求解许可，仍可从表格和论文继续研究，不得报告已完成结构求解。

- 按 [Ansys External Model 官方说明](https://ansyshelp.ansys.com/public/Views/Secured/corp/v271/en/wb2_help/wb2h_ModelLoadapp.html) 核查本机版本。文档提示 Abaqus 文件只读取第一荷载步。导入成功不能视作已恢复第二步。按 [单元支持表](https://ansyshelp.ansys.com/public/views/secured/corp/v261/en/wb_sim/ds_cdb_el_types.html) 检查 C3D8R、C3D8I、T3D2 的实际映射、积分和材料。不要假设导入后刚度、塑性、约束或接触算法等价。
- 源模型为 m、N、kg、s、Pa，全局 Y 竖直。每种厚度 11 400 个节点、7 428 个单元。节点以实例名和局部编号联合识别。nodes.csv 为全局坐标，probes.csv 为混凝土顶节 137、138 号单元中心。按坐标复核，不沿用 ANSYS 自动重编号。取轴向正应力，拉为正，Pa 除以 10⁶ 得 MPa。节点平均应力不能替代原积分点结果。
- boundary.csv 每种厚度 576 行，对应两端 192 节点三向位移。t 列为连续静力步总时间，六个时刻分段线性插值，位移用 m。109.20 m 下切面 144 点，123.50 m 上切面 48 点。B、R 同厚度共用端位移，不能额外重复施加截面力。
- constraints.csv 每厚度 108 个上端约束，每条五项，有符号系数与位移乘积之和为零。保留 36 束全长筋、每束 0.00112 m²、下端三向固定、初始拉应力 1.28×10⁹ Pa。先预压平衡，后加沿负 Y 方向的重力加速度 9.81 m/s²。不要将初应力重复施加。112 m 处原绑定和 109.20 m 干接缝是不同对象。
- 先比较 B100 两步的筋束总拉力、同方位内外层轴向应力、两侧弯矩、约束残差及法兰塑性。与 Evidence/equilibria.csv 同列比较，逐项报告差异来源。若积分点或约束不等效，注明局限。核对之前不要批量扩展。ANSYS 输出须独立标记，不得替代 Abaqus 原图或宣称已证实网格收敛。

[全部原始文件及 ODB](https://github.com/g2066203208-beep/voxel-frontier/blob/618d8e44622a3f34ffcb162c5fd66b773e7daf9b/research/wind-tower/manuscript-history/2026-12-20-multispeed/new21/interface18/README.md) · [论文版本入口](https://github.com/g2066203208-beep/voxel-frontier/blob/618d8e44622a3f34ffcb162c5fd66b773e7daf9b/research/wind-tower/manuscript-history/2026-12-20-multispeed/new21/README.md) · [局部模型来源](https://github.com/g2066203208-beep/voxel-frontier/blob/618d8e44622a3f34ffcb162c5fd66b773e7daf9b/research/wind-tower/manuscript-history/2026-12-20-multispeed/new21/interface17/README.md)。本包是跨机核对资料，未含原生 ANSYS 工程、求解器或许可证。
