# 导师18项专项：地震组合、运行荷载及模态有效质量

## 真实源
- public/thesis-studio/wind-figures/historical-control/statistics.csv @ 0c20aa66b1ceec01852c052f82a6a1cff77139ae，blob acba3e31c175b750ea7b2067b183a2f64092e24f
- public/thesis-studio/primary-data/wind-36-envelopes.csv @ 0c20aa66b1ceec01852c052f82a6a1cff77139ae，blob c4bfb8a8d3f7d0d6ca652e3cd17fde539b0c8f59
- research/wind-tower/experiments/T079/real-records/S08_158M_BEAM_PROXY_MODAL_20261102.csv @ 63f963e252977295efd7630639e15c430846d6f7，blob 55a00b58d0fe0db19dc982780be611c1bb462df5
- research/wind-tower/experiments/T079/real-records/S08_158M_BEAM_PROXY_RECEIPT_20261102.json @ 63f963e252977295efd7630639e15c430846d6f7，blob eec65677fe0bc79ac9285de03053eeeddfc880bc

## 规范和数据可得性
IEC 61400-1:2019基础版印刷79页§11.6，公开预览文本 https://previewnorm.com/iec/IEC%2061400%201%20ed%204.0-2019%20PDF.pdf#page=81 ，已核文字，原页截图调用失败；现行合并版2019+AMD1:2025官方出版信息 https://webstore.iec.ch/en/publication/26423 ，修订文本未完整取得。2024期刊文献 https://www.sciencedirect.com/science/article/pii/S2352012424000389 的索引摘录交叉支持运行荷载类别，全文访问失败。仅转述基础版条文：475a地震与额定正常发电平均、额定紧急停机、无风与切出风速空转/停机的较大运行需求组合；无公认模态取法时85%有效质量。不得将基础版核查当最新合并版认证。GB/T 50011—2010（2024版）5.1.4长周期边界的公开文本 https://yuedu.ocsyun.com/ocsyuedu/2b0fcd37e209419fb81ffc6fc691055a/690577b0c82540c3be7b5c504e957e74 ，及活动分支S05_GBT50011_2024_SIX_SECOND_BOUNDARY_15ROW_20261109.csv，建筑标准仅作研究方法边界参考。
GeoNet官方 https://www.geonet.org.nz/data/types/strong_motion 与AWS https://beta.geonet.org.nz/data/access/aws 公开渠道，实际容器尝试 https://geonet-open-data.s3.amazonaws.com/?list-type=2&prefix=seismic-products/strong-motion/volume-products/&max-keys=5 和 https://data.geonet.org.nz/seismic-products/strong-motion/volume-products/ 均DNS失败，未取得新波形。原7波及筛查保持。另查活动分支S05_ESM_2026_RELEASE_METADATA_BAND_GATE_20261104.json：3事件5对记录、20个频带点、0个设计合格，不能加入正式波组。

历史风分支：research/jiayu-wind-ntm-batch HEAD 7a8f93626e535210d9baa55b3cd7102e169d999f，4.5–8.5m/s五档×6 NTM，README明确ROSCO 2.6.0替代控制器；HEAD的pull_request/push/workflow_dispatch均未找到run（不排除其他历史提交）。research/openfast-operating-modes-20261125 HEAD e05e25704bd11a334958ed7f667b175006a47879，run 45452284473 四个0/7/10/14m/s任务均在Restore exact inputs and build isolated linearization deck失败；工件存在不代表.lin成功。未取得13档均匀风正式输出，未启动新求解。

## 实际新计算
36例按case键关联，历史统计100–700 s。对每例计算sqrt(mean(Mx)^2+mean(My)^2)，组内6种子等权，样本标准差n−1；非mean(sqrt(Mx²+My²))，非外载，峰值合弯矩单独来自已归档包络。额定NTM平均弯矩矢量模193.4596 MN·m、SD 6.1954、CV 3.2024%，平均峰值290.4828 MN·m。不能确定停机控制工况。
独立连续梁35/70单元对照：累计有效质量达到85%需4阶（88.5385%）；90%需5阶（90.9598%）；95%需9阶（95.6847%）；97%需12阶（97.1453%）。此为单向弯曲模型，不与详细空间模态直接配对。详细模型T1=6.491820s，T2=6.469561s；均超常规6s，需要专门目标谱研究。新计算未改变原模型，不新增Abaqus。
复算：node research/wind-tower/manuscript-history/2026-12-15-advisor-18-evidence/recompute.mjs（需对应历史Git对象）。正文新增表3-25、2.5.2和3.5/3.6证据段。18项回复与89标题索引同时更新。未完成正式Word/PPT/PDF、图件视觉检查、完整逐页文献对标及实际部署。

新增两张真实统计SVG：图2-8　独立连续梁模型累计有效质量随单向模态阶数的变化、图3-35　不同运行风况的塔底平均弯矩矢量模与峰值合弯矩对照；现有导师落实阅读页直接嵌入。SVG基本结构核查，不代表视觉渲染或部署验收。
