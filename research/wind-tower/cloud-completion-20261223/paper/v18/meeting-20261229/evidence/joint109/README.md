# 109.20 m 混凝土节段水平缝的法向开距与接触压力

采用[原有接触对照试算](https://github.com/g2066203208-beep/voxel-frontier/blob/0ee3061cce6f4b6298608447fbbb746d795011dd/research/wind-tower/cloud-completion-20261223/paper/v18/seam-1092/README.md)的两份 ODB。A100 原塔仅在 C30 上端与 C31 下端之间采用可分离的硬接触，摩擦系数 0.5。预压、自重平衡后，沿两档稳态 EWM 各自的 F_CONTROL 路径施加风荷载。观测面位于钢混承托面下方约 2.8 m。

| 满载指标 | 56 m/s | 70 m/s |
|---|---:|---:|
| C31 底面法向开距 [m] | [原生图](GAP56_COPEN_022.png) | [原生图](GAP70_COPEN_022.png) |
| C31 底面接触压力 [Pa] | [原生图](GAP56_CPRESS_022.png) | [原生图](GAP70_CPRESS_022.png) |
| 同一节点正开距且零接触压力 | 0 / 144 | 91 / 144 |
| 同一节点正开距且仍有接触压力 | 20 / 144 | 11 / 144 |
| 最大开距 / mm | 0.33176 | 32.31541 |
| 最大开距节点号 | 487 | 10 |
| 该节点接触压力 / MPa | 1.65553 | 0 |
| 最大接触压力 / MPa | 19.06073 | 42.84838 |

**图示。** 两个图组均取一般静力步第 22 帧，荷载比例 1.0。按未变形几何由下向上观察 C31 底面，X 轴向右、Z 轴向上。开距色标固定为 −0.003 至 0.033 m，压力色标固定为 0 至 45 MPa。灰色内壁无该接触面数据。满载是静力加载终点。图中的开距属于两节混凝土间的接触间隙，不能作为材料裂缝宽度。

**节点判据。** 同一帧、同一从面节点同时满足 COPEN > 0 与 CPRESS = 0。70 m/s 满载时 102 个节点开距为正，其中 11 个仍有压力，计入分离的节点为 91 个。56 m/s 的 20 个正开距节点均有压力。70 m/s 路径在荷载比例 0.5375 时计数为 0，第 13 帧 0.5875 时首次观察到 8 个。保存帧的间隔限制了起始位置的判定。节点数不作接触面积使用。原始 CSTATUS 中含缺省值，计数直接据开距和压力。[满载节点明细](full_load_nodes.csv)

**图件来源。** [导图脚本](viewer_109.py)在 Abaqus/Viewer 2025 中以只读方式打开已有 ODB，读取唯一接触对的 NODAL 字段并核对节点集。按[官方接触结果显示说明](https://docs.software.vt.edu/abaqusv2025/English/SIMACAECAERefMap/simacae-c-resvisvariablecontact.htm)，连续实体表面接触量由 Viewer 汇总。本次四张图均由原生 COPEN、CPRESS 的 ELEMENT_NODAL 显示直接导出，未进入会话标量备用路径。首次尝试直接指定 NODAL 为显示位置，Viewer 未提供该显示选项。使用原生接触显示后，[进程记录](viewer_run.json)退出码 0，[回放摘录](viewer_receipt.txt)含四次出图确认。

**复核。** [逐节点回读](viewer_native.json)保留接触对、字段、帧号、节点和单位。[独立检查](verify_contact.py)逐项比对 19 008 条既有节点记录和本次直接读取的 288 条满载记录，检查 INP、ODB 和原提取文件哈希。[验证结果与 SHA-256](proof.json)可用于复查。原目录使用 `python -B verify_contact.py`。重新出图时把脚本和[启动文件](run_viewer.ps1)复制到与 stage2_joint_20261227 平级的 D 盘空目录，再运行启动文件。无需重复求解。
