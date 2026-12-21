# 历史 EQ04 组合工况的动力步荷载核查

**原构造 C100 和内环加厚构造 C 均含一项额外竖向重力增量。** 其动力步在重力平衡状态上同时施加风荷载、双水平 EQ04 基底加速度及 −Y 向 9.81 m/s² 的重力增量。比较原改构造时应注明这一共同条件。两作业的绝对响应不能直接并入只施加风荷载与基底加速度的样本，也不能从等效应力峰值或位移峰值中扣减固定常数。

## C 原件

按 [GitHub 资产 900500697](https://api.github.com/repos/g2066203208-beep/voxel-frontier/releases/assets/900500697) 的 ZIP 目录分段读取 A52i9_C_20261218.zip 内的 C/run.inp、C/run.dat 和 C/source.json，逐件 SHA-256 与[原清单](../../../../2026-12-19-advisor-scope/global/artifact_manifest.json)相符。整包摘要仅引自[资产清单](../../../../2026-12-19-advisor-scope/global/assets.json)。本次未重读整包或 ODB。

- INP 第 519548、519556–519557 行为 Gravity 步及其重力数据。第 519703、519705–519706 行定义模态动力扰动步 R4_WIND600_EQ04，增量 0.005 s，时长 110 s。
- 动力步含 150 项集中风荷载。第 520163、520165 行各有一个 `*Dload, op=NEW`，仅第 520166 行有重力数据。第 520231–520232 行另有自由度 1、3 的基底加速度。EQ04 两分量在结构步 30.000～109.995 s 各有 16000 个取值。
- DAT 第 4494、4503–4504 行明确第 4 步是线性扰动分析，载荷相对参考状态取增量。即使前三步含重力平衡，动力步中的重力数据仍构成附加输入。

## C100 逆向恢复

依据[历史转换脚本第 12–17 行](https://github.com/g2066203208-beep/voxel-frontier/blob/255a8f9c5ab4187ac61144dfd511aadcf413a33a/research/wind-tower/manuscript-history/2026-12-18-native-i9/build.py#L12-L17)，从 A 母本恢复原构造法兰、筋束及钢材定义，将动力时长恢复为 600 s，按 CRLF 换行在内存中重建 70,536,136 字节。所得 SHA-256 与 C/source.json 母本摘要及[历史清单](../input/legacy_windows.json)同时一致。第 520166 行仍为同一重力增量。此次未直接下载 C100 原件。

[复核记录](C.json)列出来源、散列和关键行。运行 `python -B verifyC.py C_DIRECTORY I9_BUILD_PY FE21_DIRECTORY`，依次指定 C 解包目录、固定提交中的 build.py、含 A 作业的父目录。[脚本](verifyC.py)只写 C.json，不执行求解。
