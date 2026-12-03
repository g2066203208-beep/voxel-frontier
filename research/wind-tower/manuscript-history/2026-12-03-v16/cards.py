from pathlib import Path
import json,csv
w=Path('work/v16');docs=[json.loads(p.read_bytes()) for p in Path('work/thesis-audit').glob('*.pages')]
cards=[('1、4、5','记录与响应指标','He_Zeyu',59,'5-7','图5-7按天然地震记录分列塔顶两水平位移，随后结合图5-8和表5-4解释位移幅值相近时速度与加速度仍有差别。','本研究用同一组联合输入的包络损失与前两名间距评价筛选；多指标比较本身已有先例。'),('2','混塔几何','He_Zeyu',34,'3-2','表3-2列混凝土塔段尺寸及纵筋根数。','原表未提供每节纵筋直径；本文设计配置的配筋不能称为原型实测值。'),('3','风输入验证','Brown_2024',12,'figure 10','图10将一个10 min时间窗的风速、风向与湍流强度廓线逐项同实测比较。','本文风场图比较模拟量与目标统计量；4.96 s结构对照以详细模型计算值为参照。'),('6、7','预压力与局部接触','Compression-bending behavior',12,'fig. 18','图18给出试验中筋束预应力随加载变化的观测。','固定截面需求后附加中心压力并不重建筋束张力演化，本文只归因于规定压力下的接触响应。'),('6、7','截面局部平衡','Tan_2025_Engineering',22,'fig. 21','图21和式（14）以法向合力、摩擦及力臂建立扭转载荷承载计算。','经典平衡条件用于检查回代。本文比较两个时刻、四种高程的试件输出，并另做长度敏感性试验。')]
rows=[]
for chap,key,title,pg,term,prior,own in cards:
 doc=next(x for x in docs if title.lower() in x['title'].lower());assert term in doc['pages'][pg-1].lower()
 rows.append((chap,key,doc['title'],pg,prior,own,doc['url']+'#page='+str(pg)))
with (w/'核心引文原页.csv').open('w',newline='',encoding='utf-8-sig') as f:
 writer=csv.writer(f);writer.writerow(['章节','论证环节','文献','PDF页','原文所证','本文差异','原页']);writer.writerows(rows)
