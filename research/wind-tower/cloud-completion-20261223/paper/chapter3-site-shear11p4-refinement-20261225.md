# 第三章：嘉鱼场址ERA5代理风切变局部精化（已提交，计算中）

## 数据依据
使用研究项目已保存的2005–2025逐小时嘉鱼ERA5派生序列（源固定提交 [0f0c3dd9dea49cdfe103a15e579c0b40c53a55c9](https://github.com/g2066203208-beep/voxel-frontier/tree/0f0c3dd9dea49cdfe103a15e579c0b40c53a55c9/public/thesis-studio/figure-audit/R53)，样本位置113.925°E、30.200°N，对ERA5的u/v分量先双线性插值再取模长，参见[原归档receipt.json](https://github.com/g2066203208-beep/voxel-frontier/blob/0f0c3dd9dea49cdfe103a15e579c0b40c53a55c9/public/thesis-studio/figure-audit/R53/receipt.json)），原文件 [hourly_site_series.npz](https://g2066203208-beep.github.io/voxel-frontier/thesis-studio/figure-audit/R53/hourly_site_series.npz) 字节SHA256为 `c230432b2dafc92de4e0c03da3b4359c356393dc323aaf1ce5090bca08478ac1`。独立读取184080个逐小时时刻（2005-01-01 00:00—2025-12-31 23:00 UTC），180768个有效α；同一有效数据掩码下α=ln(U100/U10)/ln(100/10)，由U100按幂律外推实际轮毂高度161.369 m风速。分别与原数据回算值独立逐点比较，最大残差为5.551×10⁻¹⁷和3.553×10⁻¹⁵ m/s。筛选轮毂**外推**风速10≤Uhub<14 m/s，得到5532小时；此为Robertson 2019近额定研究分箱的本地代理应用，非现场实测轮毂数据。

| 分位 | α（显示三位小数） |
|---|---:|
| P5 | 0.140 |
| P50 | 0.199 |
| P95 | 0.311 |

取值规则：本研究约定用近额定分箱的P5–P95界定代表性统计范围，**不是**IEC或Robertson规定5%/95%，也不是α的硬上下限。原始全精度P5=0.14017955476718663，P95=0.31129951263272959（仅留于可复核计算）；文献依据Robertson et al. 2019 [原文](https://wes.copernicus.org/articles/4/479/2019/) 的归一化范围10%扰动思路，保留IEC正常风廓线名义α0=0.200。计算得Δα=0.0171119957865543，按用户要求取三位小数0.017，最终三档α=0.183/0.200/0.217。同一跨度换算为真实无量纲步长Δz=0.09934551300765107，不能硬写为精确0.100；正式展示为0.099，内部计算保留完整精度。独立统计复现脚本：[site-shear11p4-statistics-20261225.py](site-shear11p4-statistics-20261225.py)。

## 试验及计算
仍采用11.400m/s NTM、0°固定偏航、8°上倾，三种子20261124/104729/130363。同一原BTS采用追加确定性平均风廓线差的方法，不改变随机相位和点位脉动结构，仅BTS重编码的有限误差；两侧档位α0.183和0.217各3种子，共**6个新OpenFAST求解**。α0.200的三个原始基准不重算，必须与[原恢复验收结果](../openfast/iec-expanded/shear-recovered-results/51799221014/completion.json)的原BTS、基准OUTB及映射NPZ哈希对应。三个基准原SHA分别为：
- S01 b5d4579b05e5fe518abe7de007956698219c8c6c8b649f303a50c2ce58b12cfa
- S02 bd3647d24e82b5658cfbbf6ed6309736aa66e9ad1e6f5eb61d2cc20d6f2f330d
- S03 a18698c5a2f115bacabc4e6058684ed860b7adfa098324a559ae9cce56b624ed

统一个体时程100≤t<700 s、0.05 s、150通道映射；每种子各档RNA六分量取时间峰值绝对值，再跨三个相同种子取均值。E=(Ynext−Yprev)/(Δz·Y0.200)，按两个相邻区间报告有符号E及平均绝对E。研究区间为P5–P95，不是0.183–0.217；不能用0.034作归一化跨度，不与旧0.1–0.3宽区间的E强行排序，因为参考区间改变会影响数值。

[GitHub Actions #51809570790](https://github.com/g2066203208-beep/voxel-frontier/actions/runs/51809570790) 已启动，触发提交12ac01b0852183b51f056138e0b669e9f7e80591。结果将保存 `openfast/iec-expanded/site-shear-refined-results/51809570790/`。原9组宽范围敏感性结果保持不变；不启动Abaqus、EWM或原正式队列。

## 适用限制
ERA5 10–100m垂直风速数据是较低高度再分析风廓线代理；使用幂律外推至轮毂，并没有真实轮毂风速、风轮各高度或现场风切变同步测量。统计范围仅代表该ERA5派生序列近额定分箱的中间90%样本，不称现场风切变上下界、完整DLC认证或全局Morris敏感性排序。
