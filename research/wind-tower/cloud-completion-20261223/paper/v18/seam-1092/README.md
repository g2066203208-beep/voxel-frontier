# 109.2 m 混凝土节段接缝的静力对照

本项辅助研究仅改变第30、31节混凝土之间的接缝。TIE 保留绑定，GAP 在该缝采用可分离硬接触和摩擦系数0.5。其余连接保持原模型。先建立预压与重力平衡，再单调施加56、70 m/s稳态 EWM 的 F_CONTROL 荷载。每对均使用同一组150路荷载。横坐标为荷载比例，四例均为一般静力，输出应力已含初始状态。

## 关键结果

按同一保存帧、同一从面节点同时满足 **COPEN > 0 且 CPRESS = 0** 计数，以 single_joint/pair_results/contact_history.csv 和 contact_summary.csv 为准。接触状态量 CSTATUS 含约 −3.40×10³⁸ 的填充值。旧 ramp 表格及 details.json 中依赖状态码为零的 n_open_unloaded 无效，保留这些原文件仅为追溯。

|满载结果|GAP56|GAP70|
|---|---:|---:|
|正间隙节点 / 144|20|102|
|正间隙且零压力节点 / 144|0|91|
|正间隙且仍有压力节点 / 144|20|11|
|最大间隙 / mm|0.3318|32.3154|
|最大间隙同点压力 / MPa|1.6555|0|
|相对重力平衡时的接触面积降幅|20.83%|71.22%|

GAP56 在保存帧中未出现符合上述判据的节点。GAP70 在荷载比例0.5375时仍为0个，0.5875时首次记录到8个，无法据此求得精确起始荷载。满载时，相对各自的绑定对照，56、70 m/s两例的158 m塔顶环位移分别变化+0.12%、+9.77%，法兰外区最大等效应力分别变化+2.50%、+34.04%。接触节点数不代表开口面积，间隙不代表混凝土裂缝宽度。该接缝位于钢混过渡段下方，本试验不能证明钢混界面脱开。混凝土为弹性模型，法兰在初始平衡后已有非零等效塑性应变。两档荷载不足以确定普适的临界风速。

原筛查共75条记录，含30条时程、36条静力和9条基态，并非75次新求解。30条接缝上下各取一个邻近截面。核对4,500个截面峰值后，A100在本次两条 F_CONTROL 路径上的名义弯矩比为0.702和1.973。56 m/s的另一条 M_CONTROL 比值为1.734，不可把本次F路径结果推广到所有56 m/s工况。四次原生分析均完成，TIE和GAP各有13及14条输入警告，分析阶段均为0警告、0错误。历史试算索引单独保留，未将历史中断步骤列为新成果。

## 核验和恢复

GitHub小包含脚本、原始验收回执、重点表及校验记录，不含ODB、输入文件、许可或主机信息。受限资料包保留原输入、环境、日志及提取物。恢复时请把11个 Drive ZIP、restore_1092.py 和 DRIVE_SHA256.json 放在同一目录。下列命令只核验，另加 --restore 和一个不存在的新目录可安全复原。restore_1092.py 仅用标准库，独立数据复核另需 NumPy。

    python -B restore_1092.py --parts .
    python -B restore_1092.py --parts . --restore restored_1092
    python -B audit_1092.py restored_1092/seam_screen

主包 WT52_1092_00_core.zip 中的 RESTORE_MANIFEST.json 给出源文件长度、SHA-256、分卷顺序和分卷校验值。5个大型 NPZ 各按字节顺序分成两个标准 ZIP，单卷可单独测试。须用还原脚本复原 NPZ，不能直接拼接 ZIP。原始 ODB 只保留哈希。运行历史求解脚本不是复核步骤。

## 提取数据与日志

[脚本与核查结果](WT52_1092_GitHub_review.zip) · [逐文件摘要](SOURCE_SHA256.csv) · [分卷摘要](DRIVE_SHA256.json) · [流式还原核查](STREAM_VERIFICATION.json) · [恢复脚本](restore_1092.py)

已核验 11 个私有分卷的远端 SHA-256、字节数和存放位置，合计 285,923,360 字节。按文件原名下载到同一目录后可恢复，不需要重复求解。四份生产 ODB 留在原盘，下载包内只保存其摘要及提取结果。

- [WT52_1092_00_core.zip](https://drive.google.com/file/d/1BqnNIA563RZ1GwYettgwsVUq74QVZAhA/view) · 4338829 字节 · `6dde9146c3d58d71b8f8eea0c92fdf3bac2bc179d922b22aad3ad17c31767d6d`
- [WT52_1092_01_signed_cuts_1of2.zip](https://drive.google.com/file/d/1H_jc5PEhliST4SUcmlen8-3wC1kJ3vHp/view) · 33847097 字节 · `71666fe20cb59f55ca57754cd4049908b1434af26288ca82c20b8189615d277e`
- [WT52_1092_01_signed_cuts_2of2.zip](https://drive.google.com/file/d/1SxGx-yw_E_t_m8BrPy4SsSoUOZ4P9uaR/view) · 33847104 字节 · `56aba2e5797aa70dca76797a1f60245fa23da0ba00394601024bfddb1d31e52c`
- [WT52_1092_02_GAP56_tensors_1of2.zip](https://drive.google.com/file/d/1FcbUW3N-tDAaWsblSe0VOMAsPhUlG5ma/view) · 26857798 字节 · `40161ef6270ab4f3100c7a8e2d0e99a5c9cd9195f1c2a688426d11944425fe64`
- [WT52_1092_02_GAP56_tensors_2of2.zip](https://drive.google.com/file/d/1sKln0l9Vca6An-Nf7IE3Bi7dGYW2I_lt/view) · 26857804 字节 · `7ebb74ef18c25675898f198d27c45c55f3678027aafefa6e6a01eb107904d67e`
- [WT52_1092_03_GAP70_tensors_1of2.zip](https://drive.google.com/file/d/1RImxvoIBg-xgoZl5pBxVk2iV-jGRzMAX/view) · 26886244 字节 · `2ec955b65a33dd2ce2f949cfaf8d96f6c6a077f35cf3a903f9ae462d05fc7f1a`
- [WT52_1092_03_GAP70_tensors_2of2.zip](https://drive.google.com/file/d/1Do9XPa7lEgbWbODxX7NusB6P2GVbHBqV/view) · 26886251 字节 · `861b57c0ed10c4af9e02ba30002574ffa65dafc47c43f0ad4fa98deea06f85a4`
- [WT52_1092_04_TIE56_tensors_1of2.zip](https://drive.google.com/file/d/1tOmqr7KxmRUNoqgLy4dRXhvS25z5NBHI/view) · 26589148 字节 · `7da10bede237540dc404b2648e6da0a35364c4f8301ecdb050260f8b664f95ae`
- [WT52_1092_04_TIE56_tensors_2of2.zip](https://drive.google.com/file/d/1sayegrjIbwnGAC6r88JhBat61NoL5fab/view) · 26589155 字节 · `0f1c6f74f6aceec62de1175ddb0ac9ae9c54af5212d695c4e4b9b2ab2394925a`
- [WT52_1092_05_TIE70_tensors_1of2.zip](https://drive.google.com/file/d/1AM9fxGrvVuRRVxyA9nGbNtyaEBpXyj8d/view) · 26611962 字节 · `e50d0447ac9905d24da5c1177d07a48619c0249f14045b655c192bed10a6dfac`
- [WT52_1092_05_TIE70_tensors_2of2.zip](https://drive.google.com/file/d/199ulG9hbVTS_BvJckoU776n4vCpqUZJR/view) · 26611968 字节 · `c37c51800902406ae24f38c6d61c41d669088772e2d8308c1fdd10962744f633`
