"""Cross-index every illustration, table and numbered formula with the book.
Run with the DOCX and the .numbers.json produced by examine.py. No resampling.
"""
import csv, json, sys, io, re, hashlib
from pathlib import Path as P
from docx import Document
from PIL import Image
root=P(__file__).resolve().parents[2]
src=root/'source'
ev=src/'evidence'
prefix='paper/figsrc/'
info={}
def put(n,units,notes,files='',program='',origin='既有计算图'):
    if program:
        files=' | '.join(i if '/' in i else 'paper/data/'+i for i in files.split())
        for i in files.split(' | '):
            if i:assert (root/i).is_file() or (root/'research'/i).is_file(),(n,i)
        program=prefix+program+'.py'
        assert (root/program).is_file()
        origin='按数据绘制' if origin=='既有计算图' else origin
    info[n]=(origin,units,notes,program,files)
put('1-1','万 kW，%','2015—2024年按原稿所引[1]图131的原图标值转录，2025年按[2]核对。净增量取相邻年末差，增速以上年末为分母，2015年不计算后两项。','capacity.csv','input_figures')
put('1-2','见原图','Dong等[5]图2，CC BY 4.0。重拟图题，构造仅作背景。','https://doi.org/10.3390/buildings15203786',origin='文献原图')
put('1-3','见原图','Xing等[17]图9，CC BY 4.0。WebP无损转存为PNG，重拟图题。此图对应文献模型。','https://doi.org/10.3389/fbuil.2025.1728006',origin='文献图')
put('1-4','m','由塔段尺寸、模型体系和分析步骤整理。塔形用于定位，不按图量取尺寸。','inputs/tower_sections.csv','plots','分析路线')
put('2-1','m','标高和塔段分界按图中标注读取，局部尺寸以表2-2、表2-3为准。',origin='既有构造图')
put('2-2','mm','锚具放大示意，箭头标识部件。比例与整塔图不同。',origin='既有构造图')
put('2-3','坐标方向','A100整机网格与坐标系。竖向为Y轴，水平面为X、Z轴。',origin='既有模型图')
for j in range(4,8):
    put('2-'+str(j),'Hz','题中频率取三位小数。振型幅值取决于归一化与显示倍率，不表示实际位移。',origin='既有振型图')
put('2-8','s，m，mm，Hz','数值衰减、指数包络、拟合残差和归一化幅值谱。计算对象为静刚度校准梁模型，处理见decay.py。','free_decay.npz decay_fit.csv','plots')
put('3-1','m/s，%','100 m高度，经验超越概率用对数轴。P50、P95、P99为风速分位。')
put('3-2','年，m/s','年最大逐小时风速。两条线是分布拟合，右端包含样本年限以外的外推。')
put('3-3','m/s，%','184 080个逐时样本，组距1 m/s，左闭右开。下排位置仅表示工况风速。','wind_bins.csv','input_figures')
put('3-4','m','轮毂高161.368806 m，风轮直径178.3 m。51×51点，间距4 m，另设16个补点。圆与网格等比例，叶片仅示意。','','input_figures','几何示意')
put('3-5','m，m/s，%','正常湍流和极端湍流。原图1ETM表示按I类参数生成的极端湍流。')
put('3-6','s，m/s','TurbSim第1号风样，横轴由样本序号乘0.025 s还原，区间左闭右开。','wind114.npz wind36_check.csv wind_pairs.csv wind_sources.csv','wind_figures')
put('3-7','Hz，(m/s)²/Hz','Welch法，200 s Hann窗，重叠50%。实线为六样本谱均值，色带为极差范围，虚线按式（3-9）。','wind114.npz wind_sources.csv','wind_figures')
put('3-8','m，kN/m','分别给出均值、标准差和绝对峰值，三个面板的横轴范围不同。1ETM同图3-5。')
put('3-9','s，kN，kN·m','保留原图的力与力矩坐标。时轴起点与风场时间的定义见第3.4节。1ETM同图3-5。')
put('3-10','m，荷载分量个数','按荷载接口及坐标变换绘制。36个塔段各保留4个分量，机组参考点保留6个分量。','','input_figures','传递示意')
put('3-11','s，m/s，MN，m，MN·m，%','时程圆点为各量最大值。OpenFAST时程显示前后向弯矩，配对比较采用水平合弯矩。各组三个指标分别列出六对的变化率与中位数。','wind114.npz wind36_check.csv wind_sources.csv','wind_figures')
put('3-12','谱比，%','单条谱比与分组均谱偏差的统计对象不同。原始记录标识见records_sources.csv。','records_individual.csv records_rotation.csv','input_figures')
put('3-13','°，%','各组同时转动同一角度。末图仅选6 s以内的8个周期点。','records_curves.csv','plots')
put('4-1','s，m，MN·m','共同输出间隔0.25 s。两列为两个不同时段，竖线各标出一个控制时刻。')
put('4-2','%','横轴为对数轴。左图比较外力矩，右图比较不同截断阶数的静态投影。')
put('4-3','°，s，%','峰值变化率以相应负偏航结果为分母，右图给出两个取样间隔。')
put('4-4','m，m/s²，MN·m，MN','四个面板分别取各高度、各物理量的时程峰值，不作同一时刻解释。')
put('4-5','s，m，MN·m','D05组合，实心点对应两条时程各自峰值，空心点表示同一时刻的另一项。')
put('4-6','s，m，MN·m','D07组合，塔顶环与法兰参考截面分别读数。')
put('4-7','m，m/s²，MN·m','沿高包络，标记为两个组合的最大绝对加速度所在高程。','profiles.csv','plots')
put('4-8','s，mm','上排以各自峰值归一化。下排分段有符号投影相加后恢复相应时刻的塔顶位移。','inputs/height_sums.npz','plots')
put('4-9','s，MN·m，%','横坐标s为地震乘数份额，无量纲。色带给出各份额下控制帧对应的时间。','results/operating_segments.csv','selection')
put('4-10','%，组，帧','每条累计曲线含630组。右图按独立组内选择统计帧数，与多间隔联合选段的计数方式不同。','results/sampling.csv results/robustness.csv results/allocation_cases.csv results/allocation_frontiers.csv','selection')
put('4-11','s，MPa，%','同一组合的粗时刻和细时刻。末图只列对应条件下排序靠前的时段。','mixed_example.csv results/mixed_witness.csv','selection')
put('4-12','MPa，%','横轴为地震效应倍数，风效应保持不变。空间上界需要两个端点的全板极值。','inputs/endpoint.npz results/whole_plate_verification.csv','selection')
put('5-1','网格示意','模型分区与局部网格。尺寸及单元参数按正文和表格读取。',origin='既有模型图')
put('5-2','MN·m，m，%','左图取两个指定时刻，右图统计完整时窗的空间残差。')
put('5-3','%','比较两种双帧规则在给定13条时程中的低估率，分母为各量自身的时程峰值。')
for j in (4,5,6):
    put('5-'+str(j),'Pa','原图保留云图色标与显示平均设置。1 MPa = 10⁶ Pa。色标对应显示场，定量比较按正文规定的积分点及分区读取。',origin='既有应力云图')
put('5-7','°，MPa','内外排分别与轴弯拟合对照，正负号表示拉压。')
put('5-8','m，mm，%','左图为同一径向线上三个节点的板厚，右图为四个控制姿态的外区峰值变化。')
put('5-9','s，MPa','沿相同截线比较，增量均取改后减原值，正增量可对应负应力绝对值减小。','results/line_terms.csv','plate_figures')
put('5-10','°，m，MPa','按局部几何对应，角坐标相对280°，灰格无相应截线。两图共用分级色标，色阶间隔不等，百分数按全加厚区面积统计。','inputs/sections9216.npz','plate_figures')
put('5-11','°，MPa','同一局部位置作周向配对，分别比较膜项和弯曲项。','inputs/sections9216.npz','plate_figures')
put('5-12','s，MPa，%','均方根误差按全板计算。下图对误差平方分项。','results/secant_error.csv results/field_transfer.csv','plate_figures')
put('5-13','s，放大系数，MPa','上图为六层法兰的方向放大，下图为三层构造内区平均绝对误差。','inputs/pilot_GRADE400.npz results/calibration_locked.csv results/pilot_three_scores.csv','calib_figures')
put('5-14','无量纲','三层构造，坐标由静力参照确定。正负方向共用同一动力帧。','inputs/three_coordinates.npz results/calibration_counts.csv results/calibration_locked.csv','calib_figures')
put('5-15','10⁻³ MPa²','内区张量均方误差差值，三帧减两帧。保留有符号的交叉项。','results/residual_terms.csv','calib_figures')
put('5-16','%，mm，MPa','横轴为静力步进度。开距和压力为各自最大值，位置可以不同。','bearing_static.csv','plate_figures')
put('5-17','°，mm，MPa','同位开距和压力分开读数，上下图共用周向角，两列纵轴量程分别标注。','joint_nodes.csv','plate_figures')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(name,rr):
    with (ev/name).open('w',encoding='utf-8-sig',newline='')as f:
        w=csv.DictWriter(f,fieldnames=list(rr[0]),lineterminator='\n');w.writeheader();w.writerows(rr)
def record(docx,numbers):
    m=json.loads((src/'manuscript.json').read_text('utf8'))
    book=Document(docx)
    num=json.loads(P(numbers).read_text('utf8'))
    imgs=list(book.inline_shapes)[1:]
    draw=[];tabs=[];form=[]
    sec=''
    assert len(imgs)==len(info)==54
    for ch in m['chapters'][1:]:
        B=ch['blocks']
        for i,b in enumerate(B):
            k=b['kind'];t=b.get('text','')
            if k in ('h1','h2','h3'):sec=t
            if k=='figure' or k=='caption':
                n=t.split('　')[0][1:]
                typ='fig' if k=='figure' else 'tab'
                page=num[typ][n]
                r=dict(number=n,chapter=ch['id'],section=sec,title=t.split('　',1)[1],english=b['en'],folio=page-7,pdfPage=page,id=b['id'])
                if k=='figure':
                    path=src/b['figure_asset'];vpath=src/'vector'/(path.stem+'.svg')
                    with Image.open(path) as f:w,h=f.size
                    shape=imgs[len(draw)]
                    assert shape._inline.docPr.get('descr')==b['text']
                    assert abs(w/h*shape.height/shape.width-1)<.00002
                    origin,units,notes,prog,files=info[n]
                    assert bool(prog)==vpath.exists(),n
                    r.update(origin=origin,units=units,notes=notes,program=prog,inputs=files,image=b['figure_asset'],width=w,height=h,width_mm=round(shape.width.mm,3),height_mm=round(shape.height.mm,3),docx_ppi=round(w/shape.width.inches,1),sha256=sha(path),vector=vpath.relative_to(src).as_posix() if prog else '',vector_sha256=sha(vpath) if prog else '')
                    draw.append(r)
                else:
                    nxt=B[i+1];assert nxt['kind']=='table'
                    rows=nxt['rows'];assert all(len(q)==len(rows[0]) for q in rows)
                    n2=B[i+2] if i+2<len(B) else {}
                    note=n2.get('text','') if n2.get('role')=='note' or n2.get('text','').startswith(('注　','注：')) else ''
                    r.update(table_id=nxt['id'],rows=len(rows)-1,cols=len(rows[0]),headings=' | '.join(rows[0]),notes=note)
                    tabs.append(r)
            if b.get('equation_latex'):
                n=b['equation_label'];pg=num['eq'][n]
                form.append(dict(number=n,chapter=ch['id'],section=sec,folio=pg-7,pdfPage=pg,id=b['id'],latex=b['equation_latex']))
    for ar,ct,name in ((draw,54,'figures.csv'),(tabs,72,'tables.csv'),(form,104,'equations.csv')):
        assert len(ar)==len(set(i['number'] for i in ar))==ct
        save(name,ar)
    assert sum(bool(r['vector']) for r in draw)==26
    print('Indexed',len(draw),len(tabs),len(form),'with',sum(bool(r['notes']) for r in tabs),'table notes')
if __name__=='__main__':record(sys.argv[1],sys.argv[2])
