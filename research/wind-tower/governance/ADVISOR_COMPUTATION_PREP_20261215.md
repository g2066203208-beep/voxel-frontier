# 导师专项计算准备与真实执行记录 2026-12-15

执行边界：Abaqus仅准备，不执行求解或本机修改；OpenFAST通过GitHub Actions执行。本记录不将工作流启动视为科研完成。

## 基准Abaqus输入已生成
源：research/wind-tower/formal-run/R57-v1/R57_Formal_Wind_Seismic_V1.zip，锁定原始归档验证记录。
Run 49536142884，结论 success，产物 16877089727（30日保留）。
三份独立输入与历史原生Data Check输入SHA-256逐字节一致：
- NTM_PILOT: 73577022 bytes, d6853b59b6dbc345b5d9f657180e862be666fb4d0460d65cf13b4bdfdbdce940
- EQ04: 7955171 bytes, c51650b7ba732546e45d0152399954793ea7962b6b29a08b9edcde844eb1eef5
- 1ETM_EQ04: 74233415 bytes, 75b4b03b9a1f2556a33ac0961d6d23f391e1f352ca0597cd73c1a7f00fac8d98
当前为已有基准工况的重新生成与静态核查，不是新扩展荷载、重新Data Check、动力求解、结构改进验证或导师要求销项。
只读ODB同点积分点提取脚本：research/wind-tower/workflow/advisor_odb_readonly_extract_20261215.py，尚未在真实ODB中验证。

## OpenFAST
均匀风对照11.4、22、24 m/s，各700s，拟保留100–700s。第一轮49536012122初始化失败：原ElastoDyn的../Rotor路径未恢复。修复提交9c2f8ed03787652db939510afdd446035d206461；重跑49536315096，最后查询已进入求解及输出验收步骤，结果待核验。
新增22 m/s NTM、1ETM单种子104729研究工况，TurbSim生成800s风场，OpenFAST运行700s。工作流提交60c8870e51fc68be1d97e67f509aafc4d9c53089，运行结论尚未取得。
使用历史IEC 1-Ed3研究模板，ROSCO 2.6.0替代控制器（原DLL字节身份未确认），TwrAero=false。叶片局部气动力、风轮气动合力矩须经过坐标与传力守恒核验；不以塔底响应冒充外荷载。当前不得作为R57正式分布外载，不宣称完成紧急停机、空转、极端设计工况或新规范认证。
未修改main正式论文，待真实结果通过验收后再纳入正文。
