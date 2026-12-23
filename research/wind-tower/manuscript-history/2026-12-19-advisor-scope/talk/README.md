# 匿名汇报与复核

V31-R52-06 共15页。逐页讲稿和原始证据线索在演讲者备注中，未引用旧文献编号。第8、9、10、13页为可编辑表格，其余图片来自论文，原图以无损嵌入字节复核，逐页标题及图件指纹见 pages.txt。第4页采用R57节点位移，第5页采用K05的R4原生振型，不混用模型。第10页三工况同窗峰值、第11页整秒离散截面和第13页原改方案的全法兰保存帧各有独立统计范围。

用 artifact-tool 重新导入最终文件并渲染15页，逐页查看拼合预览 check.png，调整了频率、单位、概率和长行换行。未操作 WPS 或 PowerPoint。结构、字体、布局及导入检查见 qa_final.json，已移除两个本机运行路径。20年概率为抽样解释，7度首阶匹配为代表情景，原生应力比较仅提示局部风险。汇报没有新增求解。

## 复核与重建

在干净的工作目录内放置本目录脚本和报告。下列第一条命令仅需 Python 标准库，将交付文件作为参数传入，抽取11张嵌入图以备重建。若主文件另存于 deliver 目录，替换第一条和第三条的文件路径即可。

~~~text
python check.py Advisor.pptx --original --extract
node deck.mjs path/to/2026-12-18-followup/deliver/Advisor.pptx
node preview.mjs renders Advisor.pptx
python check.py final/Advisor.pptx
~~~

重建以 [#64 的11页主题文件](https://github.com/g2066203208-beep/voxel-frontier/blob/258cdf03550983c912bf689546de94f953c93848/research/wind-tower/manuscript-history/2026-12-18-followup/deliver/Advisor.pptx) 为第二条命令参数，其 SHA-256 为 53b8faac7b4ea3b9ce7fdf1f195eb68d77120da13753aafdcce44f4bbce87f2e。重建与逐页渲染使用 Codex 运行环境内的 Node 24、@oai/artifact-tool 2.8.266、Microsoft YaHei 字体及 presentations 技能 26.1218.11356。PPT_SKILL 指向含 container_tools 的技能根目录，PPT_PYTHON 指向运行时 Python，RUNTIME_NODE_MODULES 指向配套 node_modules。脚本优先读取工作区论文插图，归档模式自动改用 assets 内同名嵌入图。重新导出的文件包含新时间戳，指纹仅用于核对原交付件。
