# 换机交接　钢混塔筒论文与 ANSYS 对照资料

[接手步骤](START.md) · [Windows 轻量包](Start52.zip?raw=true) · [论文 Word](../paper/v16/print/Thesis.docx?raw=true) · [论文 PDF](../paper/v16/print/Thesis.pdf) · [最新局部分析](../interface18/README.md) · [唯一讨论入口 #52](https://github.com/g2066203208-beep/voxel-frontier/issues/52)

### 新电脑上的第一项工作

接手的 Codex 直接读取 Issue #52 最新留言和分支 `research/advisor-scope-20261219`。按 [START.md](START.md) 取数据、校验后，先将 4 项局部静力分析及其敏感性写入 V16 的下一版。无需依赖旧电脑盘符或转发私聊。V16 之后的计算以第 [7911748337](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-7911748337) 条评论为准。上一次成套组会文件仍是 V15 口径。

轻量包为 1 494 385 字节，SHA-256 为 `f57e0548f6a61c38c0305c43525d061789fc15c70ff0bb71e697b5706521d5a4`。解压后含 23 个文件及一份校验清单。已在 D 盘另一目录用 Windows PowerShell 解压并运行只读 [verify.ps1](verify.ps1)，验证 23 个文件、8 张表与两组应力降幅 0.516576、0.3563145 MPa。四份 INP 均为已完成作业的原件。另从 INP 重建节点、测点、截断面位移和顶部约束表。两种厚度各 576 条位移曲线与原节点输出逐值核对，最大差小于 5.1×10⁻¹⁴ m。[导出脚本](export.py) 仅在重建包时才需要 Python。本包保留计算输入，未提供经过 ANSYS 求解或等价验证的工程。

### 存储核查范围

1. [研究目录清单](git-files.csv)锁定提交 [618d8e4](https://github.com/g2066203208-beep/voxel-frontier/commit/618d8e44622a3f34ffcb162c5fd66b773e7daf9b)。在该提交的 new21 目录中，远端 667 个文件共 533 136 379 字节，已逐个核对本地文件大小和 Git blob SHA，并另列 SHA-256。包含 V16 目录 56 项、组会 19 项、interface17 目录 10 项、interface18 目录 51 项（含 4 份 ODB）。这批交接文件另计。本次补存了仅在旧机发现的 V11 匿名历史稿，旧稿不能作为当前结论依据。
2. 原工作目录中 114 个停驻算例的 342 份原始文件，其输出、日志及设置已逐例对照 [records.json](../boundary15/parked/records.json) 中的原文或记录。H120_reference.npz 与 [H120 时程分卷](../native/H120/history.json) 的实际解包结果逐字节一致。两类未重复提交散件。
3. [草稿大文件清单](release-files.csv)仅统计 Release `484239687`。297 项中，291 项已按独立清单核对文件名、ID、大小、服务器 SHA-256 和上传状态。另 4 项实际下载对照服务器摘要。2 项被替代的分卷明确标为 SUPERSEDED_SKIP。共抽取 6 项下载复核（其中 2 项也有独立清单），没有将全量 18.21 GB 逐卷重新下载。归档中的中断、诊断和 HOLD 仍按其原状态解释。
4. [原七项清单](../../../2026-12-19-advisor-scope/audit/jobs.csv)中 C、W、K03、K05、H22、J03、J05 对应的七个压缩包均已核对，共 2 755 443 425 字节。前五项为模态动力，末两项为局部静力。不要重复求解。Bridge 为中断记录。读取 [R100 的 F11](../native/R100/incomplete_job_F11.json) 时保留已经完成的 F11 步，C11 用[独立恢复包](../native/R100/dynamic.json)。H120 依 [清单](../native/H120/dynamic.json) 顺序恢复，第 016、020 卷均用带 _verified 的文件。不可把原有同序号的旧卷混入。详见[核验脚本](../native/verify13.py)。
5. 仓库公开。草稿资产保持原权限，普通克隆没有这些附件。[GitHub 官方说明](https://docs.github.com/en/rest/releases/releases)规定，只有具备推送权限的用户才能列出草稿。新机器的 Codex 连接有该仓库权限的 GitHub 账号即可按需读取。不会将账号、令牌、软件安装包或许可证写入交接包。即使暂时没有草稿权限，仍可读取公开版论文、4 个局部作业、表格和校验包。
6. 本次是研究文件核查，不覆盖旧机的全部本地文件。按[任务书](../../../../governance/ADVISOR_SCOPE_RESET_20261219.md)保留私人原始谈话的访问边界，线上使用[短引与指纹](../briefing13/SOURCES.md)、[46 条意见台账](../paper/v16/ITEMS.csv)和[逐项答复](../paper/v16/Reply.md)。[历史核查记录](../../../2026-12-19-advisor-scope/README.md)指出两份正式额定风场 BTS 当时未取得完整原件。不能将导出时程或其他试算风场说成原件，也不应据此清空旧机。

### 不依赖 Abaqus 的验收

在 ZIP 中先查看 START.md，再看 Evidence 下的一页汇报与四张表。检查 G 步 138 号外层积分点的轴向应力，确认主从面交换后的降幅变化为 31.02%。在 ANSYS 中须另查版本、结构模块及许可，并复核预压、自重两个静力步。未有新数据时，不能把已有 Abaqus 结果改标为 ANSYS 验证结果。