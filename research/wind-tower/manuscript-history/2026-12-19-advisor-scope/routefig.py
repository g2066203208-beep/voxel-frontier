"""Draw a technical flowchart with text and lines. Uses installed Microsoft YaHei."""
from PIL import Image,ImageFont,ImageDraw
from pathlib import Path
s=2
a=Image.new('RGB',(1340*s,1000*s),'white');d=ImageDraw.Draw(a)
def t(x,y,u,n=30,b=False,color='#192c36'):
 d.text((x*s,y*s),u,font=ImageFont.truetype('C:/Windows/Fonts/'+('msyhbd.ttc' if b else 'msyh.ttc'),n*s),fill=color,anchor='mm')
def line(x,y,u,v,w=2,c='#496879'):d.line((x*s,y*s,u*s,v*s),width=w*s,fill=c)
def arrow(x,y,v):
 line(x,y,x,v,3)
 d.polygon([(x*s,v*s),((x-8)*s,(v-14)*s),((x+8)*s,(v-14)*s)],fill='#496879')
def box(x,y,w,title,what):
 d.rectangle((x*s,y*s,(x+w)*s,(y+104)*s),fill='#f7fafb',outline='#718792',width=2*s)
 t(x+w/2,y+30,title,30,True,'#164759');t(x+w/2,y+75,what,27)
items=[('第一章','研究问题','高塔整体响应的控制工况能否指示钢混结合部的薄弱位置？'),
('第二章','模型建立与验证','核对分段、配筋、预压与风轮惯性，比较静力柔度及前四阶振型'),
('第三章','', ''),('第四章','',''),('第五章','',''),('第六章','结论与适用范围','比较整体与局部需求的差异，说明控制位置迁移、材料强度与增重的影响')]
for i,(tag,b,c) in enumerate(items):
 y=14+170*i
 t(74,y+51,tag,31,True,'#164759');line(152,y+51,188,y+51,3)
 if b:box(188,y,1136,b,c)
 elif i==2:box(188,y,555,'风荷载','重现期、湍流与旋转气动力');box(769,y,555,'地震作用','双水平记录、烈度与地震水准')
 elif i==3:box(188,y,1136,'单风、单震及同步组合作用下的整体响应','统一时窗与模型初态，比较位移、绝对加速度、截面内力和轴向应力')
 elif i==4:box(188,y,555,'钢混结合部传力','初态与扰动、板厚应力及风险');box(769,y,555,'内环构造改进','原构造与加厚方案三类同载对照')
 if i in [0]:arrow(756,y+104,y+170)
 if i in [1,3]:
  line(756,y+104,756,y+136,3);line(465,y+136,1046,y+136,3)
  for q in (465,1046):arrow(q,y+136,y+170)
 if i in [2,4]:
  for q in (465,1046):line(q,y+104,q,y+136,3)
  line(465,y+136,1046,y+136,3);arrow(756,y+136,y+170)
Path('figs').mkdir(exist_ok=True)
a.save('figs/route.png')
a.thumbnail((680,510));a.save('chartcheck.png')

