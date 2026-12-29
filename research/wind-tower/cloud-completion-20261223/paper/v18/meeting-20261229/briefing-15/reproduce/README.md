# 梁羽汇报的复现材料

基于[上一轮 31 页文件](https://github.com/g2066203208-beep/voxel-frontier/blob/f60af4e24a15ddbe2e660b82254b998994d4f544/research/wind-tower/cloud-completion-20261223/paper/v18/meeting-20261229/LiangYu_progress_20261229.pptx)重排。源文件名保留为 `LiangYu_progress_20261229.pptx`，SHA-256 为 `2ce9d9151c0b83955383e6c0d92b3a8894fd3d32cde5a83e957e57cec955c1d4`。当前放映文件在[上一级目录](../)。

本轮使用 Node.js 24 与工作区自带的 @oai/artifact-tool 2.8.268 生成可编辑图表及表格，WPS 输出 PDF。重现时把上述源文件置于此目录，解压 fields.zip 至保留 fields 子目录的结构，再在可使用该运行库的环境执行 `node update.mjs`。输出为 meeting_ready.pptx。脚本会留在原目录写出图表与备注核验摘要，不覆盖源 PPT，不执行求解。直接放映无需运行库。

第 7 页的风震组合原图对应 3 层法兰。第 8–9 页的七组结构对照使用同一 6 层法兰模型，法兰动力结果按共同监测点统计。第 9 页法兰板底内外缘位移差使用半径 1.600 m 和 2.485 m 的节点。内悬臂单独考察时以 1.985 m 为参考点，定义见[原生图件说明](../../evidence/sections7/README.md)。这些量均为板上两点高差。第 10 页和第 11 页的开距从两个可分离界面分别提取。第 14 页采用前期 19.202 m/s 风震组合，和第 7 页所用地震波不同。