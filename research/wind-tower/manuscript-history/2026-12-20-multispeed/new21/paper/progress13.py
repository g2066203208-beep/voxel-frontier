from pathlib import Path
from pptx import Presentation
from pptx.util import Pt,Inches
from pptx.dml.color import RGBColor
root=Path(__file__).resolve().parent/'v13/meeting'
p=Presentation(root/'Advisor.pptx')
def add(title,rows,notes):
 s=p.slides.add_slide(min(p.slide_layouts,key=lambda x:len(x.placeholders)))
 for x in list(s.shapes):x._element.getparent().remove(x._element)
 def box(x,y,w,h,txt,size,color,b=False):
  t=s.shapes.add_textbox(*map(Inches,[x,y,w,h])).text_frame;t.word_wrap=True
  r=t.paragraphs[0].add_run();r.text=txt;r.font.name='微软雅黑';r.font.size=Pt(size);r.font.bold=b;r.font.color.rgb=RGBColor.from_string(color)
 box(.45,.34,12.4,.8,title,29,'142D41',True)
 for i,(a,b) in enumerate(rows):
  y=1.55+i*1.38
  box(.5,y,2.85,.88,a,19,'006D70',True);box(3.35,y,9.4,1.15,b,18,'20394B')
 s.notes_slide.notes_text_frame.text=notes
add('上次讨论的四项意见，我怎样落实',[
('建模与验证','分别核对原型复现和详细整机的前四阶振型。文献给出首弯模拟值，高阶还缺同构型实测对照。'),
('扩展风与地震输入','整塔比较五档正常湍流。地震分别固定水准改变烈度、固定烈度改变水准，区分独立计算与线性重建。'),
('说明组合方法','用重现期和超越概率描述选样依据。先施风 30 s，再保持风荷载连续并输入双水平地震动。'),
('突出钢混结合部','删除疲劳分析。比较 112 m 交界处的响应，追踪法兰应力集中，并对内环加厚前后的三类作用逐项复核。')], '两位老师好。上次讨论后，我按这四项意见修改了六章论文。今天重点汇报交界处为什么需要单独评价，以及加厚内环后哪些指标仍然不利。逐条处理见书面回复第5至7页。')
add('三项困难及本次希望老师指导的问题',[
('模态依据','文献首阶为数值结果。第二至第四阶已核对部件运动和振型相关性。还应补充哪些独立对照？'),
('地震选波','EQ07 按首阶目标定幅后，0.40 s 谱值仅为目标的 40.38%。作为参数比较是否足够，是否需要增选记录？'),
('结合部评价','加厚后法兰全区峰值降低，外缘和名义应力比升高。建议保留为应力重分布方案，是否还需调整构造？'),
('适用范围','钢混界面采用绑定约束，无法反映开闭和滑移。局部模型在预压时已出现损伤，不能将其全部归于地震。')], '请两位老师先判断现有研究结论的适用范围。我会分别记录认可的部分、需要补充的证据和修改期限。')
add('拟议进度与下次讨论安排',[
('12 月 21 日','由我汇总两人的工作进展、困难和可参会时间。另一位同学的情况由本人确认，随后整理群内预告。'),
('12 月 22 日前后','建议与两位老师讨论 30 分钟，模态、选波、结合部各 10 分钟。会期待确认，会后 24 小时内整理纪要。'),
('12 月 27 日前','我负责修订第二、三章，提交振型对照和地震输入谱偏差表。1 月 3 日前复核第四、五章原改构造对照。'),
('1 月 7 日前','我负责核对摘要、六章结论和汇报材料，拟于 1 月 8 日前后集中汇报。以上为建议日期。')], '请老师确认方便的讨论时间。我负责汇总两位同学的进展和议题，会议结束后按事项、责任人、完成时间整理纪要。')
ids=p.slides._sldIdLst;old=list(ids)
for x in old:ids.remove(x)
for i in [1,22,2,3,4,5,6,10,7,8,9,11,16,17,18,19,12,13,14,15,20,21,23,24]:ids.append(old[i-1])
p.save(root/'Progress.pptx')
q=Presentation(root/'Progress.pptx')
out=['# 两位老师讨论用逐页讲稿','','建议用约 10 分钟汇报。时间紧时主讲第 2、6、9、12、13、15、17～18、20、23～24 页。其余页供追问时展开。','']
for i,s in enumerate(q.slides,1):
 note=s.notes_slide.notes_text_frame.text.split('Sources')[0].replace('Notes','').strip()
 assert note
 out+=['## 第 %d 页　%s'%(i,s.shapes[0].text.replace('\n','')), '',note,'']
(root/'Script.md').write_text('\n'.join(out),encoding='utf8')
