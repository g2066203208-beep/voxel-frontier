# R57 三维有限元图版（2026-12-06）

- 输入：main/public/thesis-studio/inp-archive/R57_NATIVE_REPAIR/R57_NTM_PILOT.inp，Git blob 8cf61e0cd09713ff59df6345291a39e7dd116555，9,561,785 bytes；Abaqus/CAE 2025 输出。主分支最新完整正式工况包另有ZIP，此处图件以已直接读取的R57_NTM_PILOT版本为准，不声称其与后来全部动力工况输入逐字相同。
- 实际解析100 Part/100 Instance、99,516个部件节点；C3D8R 11,904、C3D8I 7,296、T3D2 49,052、B31 150。提取25,368个实体外表面，依照实例平移计算正交投影；无生成式绘图。图版中C31纵筋152个线单元、环筋/拉筋1130个线单元，36根预应力筋。全部坐标来自该输入文件；B31仅绘中心线，未虚构气动叶片外形或基础。顶部截面为混凝土环面及纵筋端部、预应力筋的平面投影，非声称所有点位位于同一高度。
- 图版 SVG blob b54961860d5ae9cf1797d9a0e6df46ae12ba4e56，主分支保存于 public/thesis-studio/r57-model-plates/；原始渲染程序 render-r57.mjs 与 model-audit.json 同目录。工作室主入口已增加页面导航。修订分支第一章嵌入为图1-2，原文献图顺延为图1-3及1-4，技术路线顺延为图1-5；其他五章不变。
- 复现：node render-r57.mjs R57_NTM_PILOT.inp R57_model_plate.svg。未调用Abaqus求解，未修改INP或任何物理模型。当前本地环境无法取得远端SVG渲染截图，未完成浏览器实际视觉验收、Pages部署核验及Word/PDF重新装配，禁止将其写成最终排版验收通过。
