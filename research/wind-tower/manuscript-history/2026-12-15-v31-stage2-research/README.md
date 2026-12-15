# V31 第二阶段：非Abaqus独立定量研究（2026-12-15）

## 原始输入与可复算程序
- public/thesis-studio/wind-figures/wind36-review/openfast-36.csv（blob 891e7b099b506822dcc3dbaaad07bf52e7fab159）：468行通道统计，36个工况；RotThrust每工况一行。
- public/thesis-studio/primary-data/wind-36-envelopes.csv（blob c4bfb8a8d3f7d0d6ca652e3cd17fde539b0c8f59）：36个工况的合弯矩包络；按case唯一键连接，不按行序假定同步。
- public/thesis-studio/seismic-archive/v7/suite_spectrum.csv（blob 75460c052108d160410ad40872bb29ac663cdc44）：既有七波组平均谱、目标谱。
- public/thesis-studio/seismic-archive/v7/summary.json（blob d22ee28d53467ff41b93fd778308d656404d4315）：七波身份、原始及调幅PGA、倍率。均为既有真实归档，不冒称本次重新解算原始加速度。
- [复算代码](recompute.mjs)、[完整数值](results.json)、[风况统计](wind-statistics.csv)、[强度谱](scaled-spectra.csv)。运行方式：在仓库根目录执行 node research/wind-tower/manuscript-history/2026-12-15-v31-stage2-research/recompute.mjs。当前会话实际使用相同compute函数计算，未启动新的GitHub Actions。
- 频率及同帧应力来自已经确认的V31正文 7aec54e0d2e9287fb437425f27bcc50f1c28492c；不新增Abaqus审查或本机操作。

## 结果
1. 36工况严格按3档风速×2种湍流×6种子分组。11.4→19.202 m/s，NTM平均推力降低 39.06%，峰值合弯矩均值降低 24.55%；ETM对应 35.10%、21.03%。峰值相关性样本仅6个，非同步因果。最大单次弯矩仍在9.344 m/s ETM。
2. 第一阶频率平方比 1.281005，模态刚度/质量比差 28.10%，不证明单独刚度差。DTU 6–9.6 rpm 对应1P 0.1–0.16 Hz、3P 0.3–0.48 Hz；交会转速 9.2424 rpm。多阶频率仅与不同工程实测方法对照，不直接用于验收。
3. 既有七波组5%阻尼谱按固定谱形统一调幅，k=1,2,3,4,6，计算各记录PGA范围与原记录总倍率、前四阶谱需求。**未执行结构时程求解，未验证高强度选波的适用性。** 保留六、七、八度基本加速度对应关系但不将倍率情景冒称设计工况。倍率3–6存在大比例缩放问题，须另行筛选记录。
4. 57 s法兰动力应力场极值条件三角界 130.06–144.00 MPa；143.10在界内，不能证明同点叠加或屈服。20年独立年超越概率计算见results.json。
5. 实质写入第二、三、四、五章，新增3张表、2幅基于归档数据的科学图、2个公式。原始图与历史结果未改。

## 规范及文献核查
- DTU Bak 2013设计介绍，印刷页7/PDF第8页，实际查看原页截图：https://backend.orbit.dtu.dk/ws/portalfiles/portal/55645274/The_DTU_10MW_Reference_Turbine_Christian_Bak.pdf 。4/11.4/25 m/s、6/9.6 rpm。原型轮毂119 m，与本研究158 m塔筒不同。
- IEC 61400-1:2019+AMD1:2025（IEC官方页面同时列2026-10-29 COR1）：https://webstore.iec.ch/en/publication/111042 。IEC 61400-6:2020+AMD1:2025：https://webstore.iec.ch/en/publication/107942 。未取得完整版权标准；不宣称合规DLC验收。
- GB/T 18451.1—2022现行：https://openstd.samr.gov.cn/bzgk/std/newGbInfo?hcno=9717EF2EA093AC50FFC9ABB7AFA21828 。第1号修改单仍在批准（平台检索）。NB/T 10907—2021现行：https://std.samr.gov.cn/hb/search/stdHBDetailed?id=E1CE5F1D25419A1FE05397BE0A0AAD39 。
- GB 55002—2021住建部公告：https://www.mohurd.gov.cn/gongkai/zc/wjk/art/2021/art_17339_761174.html 。北京市官方勘察审查文件第18 PDF页（印刷15页）表2.2.2-1及2.2.2-2截图实际查阅：https://tzxm.beijing.gov.cn/bjpc/bjpc/article_file/36f143c2-b059-4f0a-9dce-4bcaf2d4271b.pdf 。不同烈度对应基本加速度，并非地震记录PGA。
- GB/T 50011—2010 2024局部修订公告：https://www.mohurd.gov.cn/gongkai/zc/wjk/art/2024/art_17339_778179.html 。GB 18306—2015第1号修改单2026-02-27实施：https://dzj.baoji.gov.cn/col3813/col3811/202604/t20260407_1261239.html 。尚未取得具体场址新旧地勘，不锁定工程参数。
- Xing等，DOI 10.3389/fbuil.2025.1728006，实际发布2026-01-02、卷11(2025)，全文2.1/2.3.1，图5/6：不同154.16 m塔筒的前三个识别频率，不作为本文直接验证目标。https://www.frontiersin.org/journals/built-environment/articles/10.3389/fbuil.2025.1728006/full
- 张玉红等2026，DOI 10.19912/j.0254-0096.tynxb.2024-2428，作者及47(5):314–323核实，公开摘要；锥直转换段区别于钢混连接。https://www.tynxb.org.cn/CN/10.19912/j.0254-0096.tynxb.2024-2428 。原文PDF尚未成功读出。
- 学位论文检索本批未完成全库及全页对照；未获取正式校方Word模板。新增引用按首次出现顺序重排，旧号见reference-map-stage2.json。图内旧引用仍待逐图核验。

## 剩余关键工作
多阶振型配对及实际独立验证未完成；运行风22/24及低速6 m/s为建议研究工况，尚未新运行；停机EWM等级和参数未确定；扩展地震波组尚非工程设计输入；过渡区局部非线性损伤及改进验证未完成。不存在真实新结构求解结果。Word/PDF及在线部署未验收。
