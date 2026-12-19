# V31-R52-07 匿名汇报

本版保留上一版15页主题与全部11张原图、4张可编辑表。第1页只更新版本，第4页补充低预压详细模型的首频偏差，第10页明确IR120、160 m参考点和16 000个历史采样点。第11页把风时程57 s、地震动27 s的同帧截面弯矩与80个整秒的峰值比较分开。第14页在三类作用的303对保存帧上，区分应力、应力比及两个工况共同的风载前史。两页均更新演讲备注，所引CSV由本轮 review.py 生成。未启动新求解。

## 重建和核验

在空工作目录放置本目录脚本及 qa_final.json，以下各命令中的路径指交付件、原11页模板及其重建结果。使用 Python 3 标准库、Codex Node.js 24、artifact-tool 2.8.266、微软雅黑和 presentations 技能 26.1218.11356。PPT_SKILL 指向技能根目录，PPT_PYTHON 指向 Python，RUNTIME_NODE_MODULES 指向 Node 运行时的 node_modules。

~~~text
python check.py Advisor.pptx --original --extract
node deck.mjs path/to/2026-12-18-followup/deliver/Advisor.pptx assets
python check.py final/Advisor.pptx
node preview.mjs _stage7/preview final/Advisor.pptx
~~~

[原主题](https://github.com/g2066203208-beep/voxel-frontier/blob/258cdf03550983c912bf689546de94f953c93848/research/wind-tower/manuscript-history/2026-12-18-followup/deliver/Advisor.pptx) 的 SHA-256 为 53b8faac7b4ea3b9ce7fdf1f195eb68d77120da13753aafdcce44f4bbce87f2e。重建后的时间戳不同，原件指纹仅核对已交付文件。pages.txt逐页列标题与图片字节哈希，qa_final.json列文件及版面检查、与上版逐页比对结果。已重新导入汇报文件并渲染15页，未在 WPS 或 PowerPoint 上执行。

