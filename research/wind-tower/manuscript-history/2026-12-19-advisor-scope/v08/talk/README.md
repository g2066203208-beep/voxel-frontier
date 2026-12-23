# 学位论文汇报 V31-R52-08

本版在 V31-R52-07 的 15 页汇报上直接修改，保留全部 11 张图和 4 个可编辑表格。TALK.md 与逐页演讲备注对应。第 5 页比较同阶与跨阶的两组测点，第 8 页区分地震响应算例与谱筛选，第 10 页说明加速度峰值合成，第 11 页检查同步删帧，第 14 页给出板厚变化后的临界降幅和锚固带代价。封面仅更新版本号。

## 重建

使用配有 presentations 技能 26.1218.11356、Node.js 24、@oai/artifact-tool、Python 3 和 Pillow 的环境。在空工作目录放置本目录的三个脚本。PPT_SKILL 指向技能根目录，PPT_PYTHON 指向 Python 解释器，RUNTIME_NODE_MODULES 指向运行时的 node_modules。命令中的 SOURCE 是原稿 research/wind-tower/manuscript-history/2026-12-19-advisor-scope/v07/deliver/Advisor.pptx 路径。源文件指纹由脚本核对。每次重建须使用新的空工作目录。

~~~text
node --check preview.mjs
node --check deck.mjs
node preview.mjs before SOURCE
node deck.mjs SOURCE
node preview.mjs after final/Advisor.pptx
python check.py SOURCE
~~~

## 核验

本次在 Artifact Tool 重新导入后逐页渲染检查，未操作 WPS 或 PowerPoint。封面标题样式自动识别器未能解析原模板多行样式，故按已有文件编辑流程保留原封面，逐字节比对其标题节点，含原文字、样式及位置。检查脚本同时核对11张图片、全部表格原值及15页讲稿。未修改正文的9页渲染文件与原稿完全一致。测试副本中分别修改第8、9、10、13页表格首末单元格并重开，核对修改值。表内加速度独立峰值取四位小数，两个原始峰值之和按未取整数值0.681156108与0.396380962计算，约为1.0775 m/s²。
