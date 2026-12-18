# 论文与汇报　V31-R52-04

[论文 Word](../deliver/Thesis.docx)和[论文 PDF](../deliver/Thesis.pdf)为六章研究阅读版。[汇报 Word](../deliver/Advisor.docx)、[汇报 PDF](../deliver/Advisor.pdf)及[汇报 PPT](../deliver/Advisor.pptx)用于阶段讨论。全文源文件位于仓库 public/thesis-studio/editor-data/manuscript-advisor-v31.json。保留研究稿状态，未替换主分支或历史下载，不作学位提交版或工程验收文件。

| 问题 | 论文 PDF 页码 | 证据及解释 |
|---|---:|---|
| 研究路线、频率与振型 | 10、22–27 | 原型及低预压模型分列。图2-6用原值重绘。16块中用于计算的频率原值见 online_revision.review52_04.modal_frequency_raw，正文以四位小数展示。 |
| 代表场地 | 74–75、90–91 | 表3-34区分烈度和水准。表4-11为7度罕遇长周期敏感性，表4-12为6、7、8度设防地震。图4-13展示首阶匹配后的缺谱。 |
| 同窗高风速 | 78 | 160 m参考点的逐增量峰值与158 m顶环的保存帧峰值分列。 |
| 锚固圈及换材 | 104–108 | 表5-13为归一化需求，表5-14为固定需求筛查，表5-16为新平衡态实算。图5-10区分锚固方程节点和积分点。 |
| 预压初损伤 | 106–108 | 表5-15为端面与网格敏感性，另列下移切面结果。嵌入整塔支线仅到预压伪时间0.312711。 |
| 归纳 | 2–3、109–110 | 中英文摘要及第六章均保留动力塑性和实际场址限制。 |

## 文件核验

[核验记录](verification.json)列出正文及五个文件的SHA-256、字节数和共同显示值检查。对947块原文保留既有模型数据，修订后共997块。正文文件的换行按仓库工作区处理，跨系统若字节不同，另以解析后JSON对象核对。verify.py读取同一目录的相对路径并重新生成核验记录，依赖Python、lxml和pypdf。

全篇Word含66个原生数学公式、73张表及77个内嵌图形。目录按章、节列页，原稿未填写的致谢不生成空白页。审核用WPS文字将两份Word分别导出为114页和8页PDF，再用Poppler逐页渲染，查看全篇版面和主要改动页，检查汇报各页。PPT由Artifact Tool重新导入、渲染并逐页查看，11页均有讲者备注与来源，未在Microsoft PowerPoint内验证。原生云图沿用原稿图片及图例，图中节点平均值与表中积分点值的口径有别。文档检查不能代替原生结果验证或全篇引文复核。

## 排印复现

在独立空目录中建立 publish 子目录，脚本路径以本目录为准。revise.py 的输入为固定提交 37da31b00fa698e72c503ebfe279649fd5b1db9b 的原稿 JSON，脚本将修订结果写到 publish。也可将本分支修订后正文直接复制至 publish。下列命令中的变量指向仓库根、脚本目录及原 i9 交付目录。

~~~powershell
$doc = "$repo/research/wind-tower/manuscript-history/2026-12-18-followup/document"
$i9 = "$repo/research/wind-tower/manuscript-history/2026-12-18-native-i9/deliver"
New-Item -ItemType Directory -Force publish
Copy-Item "$repo/public/thesis-studio/editor-data/manuscript-advisor-v31.json" publish/
node "$doc/figures.mjs" "publish/manuscript-advisor-v31.json" "$repo/public/thesis-studio"
python "$doc/recover_figures.py" "$doc/../deliver/Thesis.docx"
$env:PANDOC = (Get-Command pandoc).Source
python "$doc/thesis.py"
python "$doc/advisor.py" "$i9/Advisor.docx"
& "$doc/render.ps1" publish/Thesis.docx
& "$doc/render.ps1" publish/Advisor.docx
~~~

图件转换使用sharp。两幅开放许可引图取自原著，图1-2为Dong等[5]原文第4页图2，在Word中以图片裁切属性限定范围，图1-3为Xing等[15]图9。recover_figures.py从本版Word取回这两幅内嵌图供复排，避免依赖临时图链。modal.py用Matplotlib复现图2-6。Word生成依赖python-docx、Pillow及Pandoc，PDF导出使用Windows WPS COM。演示文稿生成脚本deck.mjs以原i9的Advisor.pptx为参数，依赖安装了Artifact Tool及演示文稿技能的运行环境，PPT_SKILL、PPT_PYTHON、RUNTIME_NODE_MODULES分别指向技能、Python及Node依赖目录。二进制再导出可能随字体、渲染器及时间戳而异。
