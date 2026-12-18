# 风与地震荷载作用下钢—混凝土混合式风力机塔筒动力响应及结构性能研究

武汉理工大学硕士学位论文研究稿 V31-R52-04 · 2026年12月18日 · [原复核要求](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-7839370864) · [草稿 PR #64](https://github.com/g2066203208-beep/voxel-frontier/pull/64)

**论文全文**　[Word](deliver/Thesis.docx)　[PDF，114页](deliver/Thesis.pdf)　[编辑源](../../../../public/thesis-studio/editor-data/manuscript-advisor-v31.json)

**导师讨论**　[31项逐条回复与安排](ADVISOR_REPLY.md)　[汇报PPT，11页](deliver/Advisor.pptx)　[汇报Word](deliver/Advisor.docx)　[汇报PDF，8页](deliver/Advisor.pdf)

建议先读论文第105–108页。整塔位移变化很小的情况下，法兰局部控制点可由折转区移至锚固圈。内环加厚使组合等效应力峰值降低6.74%，按厚度对应的名义屈服强度归一后仅改善0.417%。在锚固圈周围，换材可降低预压形成的局部塑性峰值，仍有36处锚固位置需要检查。由此把板厚、材料和锚固传力分开评价。

|论文问题|研究证据|解释边界|
|---|---|---|
|频率与振型是否相符|第2章图2-6、表2-9与2-10、[16个展示区块核验](document/verification.json)|保留原始精度。第三、四阶的独立同类参考仍不足|
|强度与组合如何选择|第3、4章，[九组参数与谱](spec/README.md)、[同水准三档对照](spec/levels/README.md)|Ⅱ类第一组为研究假设。首阶匹配后短周期仍缺谱，不能等同场址验收|
|高风速和局部控制位置|第4章、第5章图5-10，[原时程](../2026-12-18-native-i9/data/)、[锚固方程和毛坯](mat/README.md)|风速、映射及样本均有差异。名义应力比不是验算结论|
|能否消除预压初损伤|第5章表5-15、表5-16，[反力、切面、网格、整塔初态](native/README.md)|N100、N120为理想弹塑性钢材对照。嵌入局部混凝土损伤与干接缝的整塔支线在预压时外部停止，未开展该支线动力计算|
|改材后性能如何|第5.4.8节、第6章及中英文摘要，[逐点读取](mat/ip_check.json)|与同厚Q355比，重力末最大PEEQ分别低37.08%、45.26%。材料供货、接头及循环本构仍待实证|

## 数据版本

从 `37da31b00fa698e72c503ebfe279649fd5b1db9b` 延续研究分支。原七项作业全部继承。只读K05、J03、J05原生数据库和前序归档数据。本轮新增6项完整初态或敏感性求解（Flat、Fine、Both、Cut、N100、N120），另有1项未完成的整塔诊断Bridge。降阶同步组合另列，未计入Abaqus完成数。四个新增草稿Release包已回读，通过压缩包SHA-256、CRC及71个成员的逐一校验。详见 [PT](native/results/PT_release.json)、[Cut](native/results/Cut_release.json)、[N](native/results/N_release.json)、[BridgePartial](native/results/BridgePartial_release.json)。

文档题名、目录、公式、引用、原始值和章节内容以本版为准。研究稿保留学校与论文题名，未代填个人签名和致谢。主分支、旧下载入口、私人原件和老师群均未改动。本目录不作设计安全签证。
