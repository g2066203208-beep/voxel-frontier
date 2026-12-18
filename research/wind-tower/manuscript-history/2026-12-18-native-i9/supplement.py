# coding: utf-8
from pathlib import Path as P
import json,shutil
body='取高程105.56～112.00 m的第30和31节混凝土塔段，保留中间高程109.20 m处干接缝，采用C65混凝土损伤塑性模型和摩擦系数0.50的硬接触。两端各144个节点依次施加预压、重力及法兰控制帧所对应的整塔位移，重力步计入截取段自重。选取EQ03的72 s与EQ05的20 s进行准静力复核。'
result='两种加载路径下的最大接触压力分别为17.41 MPa和13.39 MPa，所选帧均未出现正开口。相对于重力末态，逐积分点计算的最大拉伸损伤增量分别为0.1465和0.0584，最大压缩损伤增量分别为0.0602和0.0245。'
limit='重力末态的最大拉伸损伤已达0.749，损伤热点位于顶节，受端面位移约束影响。局部计算未计入中间循环及惯性效应，不能将上述增量解释为全时程地震损伤，也不能由两个时刻推断接缝始终闭合。'
f=P('public/thesis-studio/editor-data/manuscript-advisor-v31.json');m=json.loads(f.read_text(encoding='utf8'));a=m['chapters'][5]['blocks'];j=next(i for i,b in enumerate(a) if b['id']=='adv31-ch5-5');a[j:j]=[dict(id='joint18-'+str(i),kind='text',style='Normal',has_math=False,has_media=False,text=t) for i,t in enumerate([body,result,limit]) if not any(b['id']=='joint18-'+str(i) for b in a)];f.write_text(json.dumps(m,ensure_ascii=False,indent=2),encoding='utf8')
s=P('brief.py').read_text(encoding='utf8').replace('                                            2026 年 12 月','').replace("d.save(out/'Advisor.docx')",'''page('第30道干接缝的局部非线性复核')
p('''+repr(body)+''')
table([['评价量','EQ03 第72秒','EQ05 第20秒'],['最大接触压力 / MPa','17.41','13.39'],['接触面积 / m²','6.5315','6.5306'],['最大拉伸损伤增量','0.1465','0.0584'],['最大压缩损伤增量','0.0602','0.0245']])
p('两帧均未出现正开口。损伤增量由各积分点的末态与重力平衡态作差后取最大值。')
a=d.add_paragraph();a.alignment=1;a.add_run().add_picture('plates/J03_DAMAGET2.png',width=Cm(10.4));a=d.add_paragraph('图4　EQ03第72秒切面位移作用下的混凝土拉伸损伤变量');a.alignment=1
p('''+repr(limit)+''')
d.save(out/'Advisor.docx')''');exec(compile(s,'brief.py','exec'))
s=P('deck.mjs').read_text(encoding='utf8').replace("for(const [i,", "pages.push(['局部复核显示顶节损伤需求较高','109.2 m 干接缝在两个控制帧均未张开','EQ03 和 EQ05 所选位移路径的拉伸损伤最大增量分别为 0.1465 和 0.0584。预压阶段已有损伤，准静力结果仅用于辨识敏感区域。','J03','EQ03 第 72 秒位移对应的拉伸损伤']);\nfor(const [i,").replace("name+'_flange.png'","name+(i==6?'_DAMAGET2.png':'_flange.png')").replace("txt(cap+'，重建等效应力（Pa）'","txt(i==6?cap:cap+'，重建等效应力（Pa）'").replace('deliver/Advisor.pptx','deliver/Briefing.pptx').replace("name+'_flange.png。","name+(i==6?'_DAMAGET2.png':'_flange.png')+'。").replace('材料损伤与干接缝开闭仍需验证','整塔模态分析的适用范围');P('final.mjs').write_text(s,encoding='utf8')
