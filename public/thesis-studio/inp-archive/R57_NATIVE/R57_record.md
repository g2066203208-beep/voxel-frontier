# R57 · NTM PILOT 原生修复记录
模型标识 R57，Abaqus/CAE 与 Standard 2025。通过 Abaqus MCP 在 R56 的 CAE 会话中另存并编辑，100 个实例。工况保留 20 s 和最大动力增量 0.025 s。原始 R56 未覆盖。

| 项目 | 修复前 | R57 及验证 |
|---|---|---|
| 风载 | 原始 INP 在 R46_36_U_D3 后含空数据行，报告非活动节点 0 | 对照 150 个 CAE Region 与原节点成员、自由度、系数、幅值；401 个时刻逐通道比较。有效载荷保持，CAE 重新生成载荷卡清掉空行。独立 CAE 对照副本只加回该空行，即复现同一错误 |
| 叶片 | 150 根 B31 在导入后没有截面 | KeywordBlock 保存全部 150 套通用截面、方向、E/G、横向剪切刚度与剪切中心。导出逐卡完全一致 |
| RNA 惯量 | 节点 900001 的 I23 从 −28278.60573306 变为 0 | DTU 轴向集中惯量 325700 kg·m²，轴倾角 5°。CAE 特征使用局部主轴，变回全局后 I23 为 −28278.60573306。310 个特征逐节点复核，导出保留原质量、其余惯量和阻尼系数精度 |
| 纵筋 | 旧 T077 BF1 为第 25/28 段 D40/D36；R56 为 D50/D40 | 查 R39 配筋布置表及 R44 继承记录，两段均 76 根/层，直径 D50/D40 一致。本次沿用此研究版本。最终工程定版仍缺独立批准文件 |
| 法兰与连接 | 过渡法兰双侧 Tie，36 处四点插值顶锚 | 对照 108 条方程及 5 个 Tie。法兰 36 个六边界节点孔；6912 个 C3D8I，CAE 原生质量检查 0 失败、0 警告。55296 个初始高斯点均正 Jacobian；最小缩放 Jacobian 0.997975，单元 1710。三处钢段 Tie 有微小位置调整。未检出未绑定或过约束错误 |
| 材料 | CAE 导出漏掉 C65/C70 两张拉伸损伤表 | KeywordBlock 恢复原表及压缩恢复参数，Data Check 通过 |
| 分析步和输出 | 动力场输出导入后 frequency=0；历程接触输出遗漏；原卡混用 OP | 五步逐步恢复原请求、零初速和接触控制；动力场输出合并为 10 个区间，钢筋场由 2 个区间增至 10 个，历程保持逐增量；输出覆盖警告消除 |
| 预应力平衡 | 首增量 0.001，首次试算 5 次切回，未接受任何增量 | 恢复原全局接触控制，首增量改为 0.05，保留原最大 0.05、最小 1e−8 及收敛容限；同一作业依次运行 PT、重力、复核、30 阶模态和 NTM 动力 |
| 求解状态 | 原始输入预处理终止 | 最终导出通过原生 Data Check；R57_PT_RETRY 运行中。最近接受的 STA 行见下 |

```
STEP INC ATT SEVERE EQUIL TOTAL TOTAL_TIME STEP_TIME INC
1    12   1     0     1     1  0.600      0.600      0.05000
```

每个作业的 DAT、MSG、STA、LOG（按实际生成）、CAE 截图、修复前后值及逐项对照见证据包。诊断作业 R57_blank_probe 为预期失败。几何质量指标对应初始构形。各求解阶段以 STA 与 ODB 的有效收敛帧为准。

依据：[DTU 10 MW HAWC2 模型](https://www.hawc2.dk/models/dtu-10-mw)，[DTU 集中质量与轴向惯量定义](https://toolbox.pages.windenergy.dtu.dk/WindEnergyToolbox/notebooks/hawc2/InputFileWriting.html)，[项目 R39 配筋表](https://github.com/g2066203208-beep/voxel-frontier/blob/8990f763845e1498ceb603eb256038c06dc8a1b4/public/thesis-studio/rebar-verification/r39-cage-layout.csv)。
