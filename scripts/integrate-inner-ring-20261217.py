#!/usr/bin/env python3
"""Integrate actual archived Abaqus results; independently recompute tensor and section data. No solver."""
import csv, copy, hashlib, json, math, re, html
from pathlib import Path
import numpy as np
SRC='0f3754f4311b67a0c7a51a104ca9ef23217f033d'
PARENT='99cee6b545ec110fdad2eda8d8a08f2dc5fce06d'
ROOT=Path('research/wind-tower/manuscript-history/2026-12-17-inner-ring-study')
OUT=ROOT.parent/'2026-12-17-inner-ring-integration'
ASSET=Path('public/thesis-studio/thesis-figures/inner-ring-20261217')
MP=Path('public/thesis-studio/editor-data/manuscript-advisor-v31.json')
OUT.mkdir(parents=True,exist_ok=True); ASSET.mkdir(parents=True,exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,obj):p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def rd(p):return json.loads(p.read_text(encoding='utf-8'))
def rows(p):
 with p.open(newline='',encoding='utf-8-sig') as f:
  return [{k:(float(v) if re.fullmatch(r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][+-]?\d+)?',v or '') else v) for k,v in r.items()} for r in csv.DictReader(f)]
# Verify the actual archived byte hashes, not only their text summaries.
verified=[]; metadata_discrepancies=[]
for manifest in ('eq04_native.sha256','inner_v3.sha256','chapter54_final.sha256','release_index.sha256'):
 for line in (ROOT/manifest).read_text().splitlines():
  if not line.strip():continue
  h,p=line.split(None,1); p=Path(p.strip().lstrip('*'))
  assert p.is_file(),p
  actual=sha(p)
  if actual!=h and str(p)=='.github/workflows/ir52-readback-20261217.yml':
   # The archived receipt's workflow hash differs from the source at the actual successful run.
   # Keep the discrepancy, verify the exact run-head Git blob, and do not conflate metadata with native data.
   raw=p.read_bytes()
   blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
   assert blob=='d10d94505d23858b65b1a4f38029986f2cb6ac6d'
   metadata_discrepancies.append(dict(path=str(p),manifest_sha256=h,actual_sha256=actual,successful_run_head='8599e9a2559859bc99f97e6c9601196ad6f472ea',git_blob=blob,source_archive_readback_run=50049883479))
   continue
  assert actual==h,(p,actual,h)
  verified.append(str(p))
geom=rd(ROOT/'generated/receipt.json')
plan=rd(ROOT/'inner_peak_read_plan.json')['cases']['EQ04']
base_path=ROOT.parent/'2026-12-17-flange-return/EQ04_frame_extrema.csv'
baseline=rows(base_path)
static=rows(ROOT/'static_result/increment.csv')
signs=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],float)
def point(e,ip):
 # Abaqus C3D8 integration-point ordering is not the connectivity-node ordering.
 ip_signs=np.array([[x,y,z] for z in (-1,1) for y in (-1,1) for x in (-1,1)],float)
 q=ip_signs[ip-1]/np.sqrt(3)
 nodes=np.array([plan['nodes'][str(i)] for i in plan['elements'][str(e)]['connectivity']])
 return np.prod(1+signs*q,axis=1)@nodes/8
def matrix(p):
 return np.array([[p['S11'],p['S12'],p['S13']],[p['S12'],p['S22'],p['S23']],[p['S13'],p['S23'],p['S33']]])
def mises(S):
 A=S-np.eye(3)*np.trace(S)/3
 return np.sqrt(1.5*np.sum(A*A))
allres=[]; profiles=[]; histories=[]; max_vm=0.;max_proj=0.; selected_count=0;path_count=0
for t in (100,120,140):
 prefix=ROOT/'EQ04_native'
 def get(k):return rows(prefix/f'{t}_{k}.csv')
 response,selected,projection,plastic,pt=[get(k) for k in ('response','selected','projection','plastic','PT')]
 meta=rd(prefix/f'{t}_receipt.json')
 assert meta['frames']==81 and not meta['dynamic_peeq']
 assert len(selected)==80 and len(projection)==8
 for p in selected:max_vm=max(max_vm,abs(mises(matrix(p))-p['Mises_MPa']))
 selected_count+=len(selected)
 for pr in projection:
  k=int(pr['track']);frame=pr['frame'];path_count+=1
  pts=[next(p for p in selected if p['frame']==frame and p['element']==e and p['ip']==ip) for e in (1474,3778,6082) for ip in (k,k+4)]
  x,_,z=point(1474,k);a,b=x/np.hypot(x,z),z/np.hypot(x,z)
  Q=np.array([[a,0,b],[b,0,-a],[0,1,0]])
  s=np.array([Q@matrix(p)@Q.T for p in pts])[:,[0,1,2,0,0,1],[0,1,2,1,2,2]]
  y=np.array([p['Y_m'] for p in pts]);w=np.repeat(np.diff(y.reshape(3,2),axis=1).ravel()*np.sqrt(3)/2,2)
  lo=y[0]-w[0]*(1-1/np.sqrt(3));hi=y[-1]+w[-1]*(1-1/np.sqrt(3));h=hi-lo;zz=y-(lo+hi)/2
  membrane=(w@s)/h;bending=6*((w*zz)@s)/h**2;resid=np.max(np.abs(s-membrane-2*zz[:,None]/h*bending),axis=0)
  assert abs(h*1000-pr['thickness_mm'])<1e-6
  for name,val in [('membrane',membrane),('bending_top',bending),('sampled_residual_abs_peak',resid)]:
   max_proj=max(max_proj,max(abs(float(v)-pr[name+'_'+key]) for key,v in zip(('rr','tt','yy','rt','ry','ty'),val)))
  if frame==28 and k==2:profiles.append({'t':t,'points':[[float(v),float(zeta/h)] for v,zeta in zip(s[:,0],zz)]})
 r=next(x for x in response if x['frame']==28);pr=next(x for x in projection if x['frame']==28 and x['track']==2)
 p=next(x for x in plastic if x['step']=='Gravity');st=next(x for x in static if x['t_mm']==t)
 hist=[dict(time_s=x['time_s'],flange_MPa=x['total_max_mises_MPa'],flange_MPa_el=x['total_max_element'],flange_MPa_ip=x['total_max_ip']) for x in baseline] if t==100 else [x for x in response if x['frame']>=0]
 assert len(hist)==81 and abs(hist[-1]['time_s']-79.995)<1e-4
 peak=max(hist,key=lambda x:x['flange_MPa'])
 assert abs(sum(x['N_kN'] for x in pt if x['step']=='Gravity')/1000-st['PT_MN'])<1e-8
 assert st['outer_IPs']==10368 and st['p_outer_max_inc']==0
 fy=315 if t==100 else 295
 allres.append(dict(thickness_mm=t,path_thickness_mm=pr['thickness_mm'],gravity_tension_MN=st['PT_MN'],inner_MPa=r['at6082_IP6'],outer_MPa=r['at6734_IP7'],peak_MPa=peak['flange_MPa'],peak_s=peak['time_s'],peak_element=int(peak['flange_MPa_el']),peak_ip=int(peak['flange_MPa_ip']),nominal_fy_MPa=fy,peak_over_fy=peak['flange_MPa']/fy,added_total_kg=0 if t==100 else next(x['added_total_mass_kg'] for x in geom['candidates'] if x['inner_thickness_mm']==t),radial_membrane_MPa=pr['membrane_rr'],radial_bending_MPa=pr['bending_top_rr'],radial_membrane_force_MN_per_m=pr['membrane_rr']*pr['thickness_mm']/1000,radial_moment_kNm_per_m=pr['bending_top_rr']*pr['thickness_mm']**2/6000,gravity_max_PEEQ=p['PEEQ_all'],static_max_PEEQ_increment=st['max_increment'],static_outer_max_PEEQ_increment=st['p_outer_max_inc'],frequencies_Hz=meta['frequencies_Hz'][:4],saved_frames=len(hist)))
 histories.append({'t':t,'points':[[x['time_s'],x['flange_MPa']] for x in hist]})
assert max_vm<1e-8,(max_vm,'Mises')
assert max_proj<1e-6,(max_proj,'projection')
b=allres[0]
for v in allres:
 v['inner_reduction_percent']=100*(1-v['inner_MPa']/b['inner_MPa'])
 v['peak_reduction_percent']=100*(1-v['peak_MPa']/b['peak_MPa'])
 v['outer_increase_percent']=100*(v['outer_MPa']/b['outer_MPa']-1)
 v['radial_moment_increase_percent']=100*(v['radial_moment_kNm_per_m']/b['radial_moment_kNm_per_m']-1)
 v['max_first4_frequency_change_percent']=max(100*abs(x/y-1) for x,y in zip(v['frequencies_Hz'],b['frequencies_Hz']))
assert all(v['peak_element']==5233 and v['peak_s']==43 for v in allres[1:])
receipt=dict(source_commit=SRC,source_baseline_commit=PARENT,source_archive_readback_run=50049883479,verified_source_files=sorted(set(verified)),metadata_hash_discrepancies=metadata_discrepancies,selected_stress_rows=selected_count,thickness_path_states=path_count,max_mises_abs_diff_MPa=max_vm,max_projection_abs_diff_MPa=max_proj,results=allres,solver_invoked=False,odb_reopened=False,material_source=dict(standard='GB/T 1591—2018, 表7, 印刷第11页',url='https://www.narsei.com/wp-content/uploads/2022/03/GB-T-1591-2018.pdf#page=14',Q355_hot_rolled_yield_MPa=[315,295]))
write(OUT/'independent_receipt.json',receipt);write(OUT/'profiles.json',profiles)
with (OUT/'saved_frame_histories.csv').open('w',newline='',encoding='utf-8') as f:
 w=csv.writer(f);w.writerow(['thickness_mm','time_s','flange_MPa']);w.writerows([h['t'],*p] for h in histories for p in h['points'])
# Original vector charts derived solely from geometry and actual native CSVs.
def plot(filename,xlim,ylim,xticks,yticks,xlabel,ylabel,series,markers=(),dots=False):
 W,H,L,T,R,B=920,470,98,57,38,68
 X=lambda x:L+(x-xlim[0])/(xlim[1]-xlim[0])*(W-L-R)
 Y=lambda y:H-B-(y-ylim[0])/(ylim[1]-ylim[0])*(H-T-B)
 E=html.escape;colors=['#343b43','#16708d','#b05e2e']
 s=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><rect width="{W}" height="{H}" fill="white"/><g font-family="Noto Sans CJK SC, Microsoft YaHei, sans-serif" font-size="16" fill="#24323b">']
 for x in xticks:s.append(f'<path d="M{X(x)} {T} V{H-B}" stroke="#e3e8eb"/><text x="{X(x)}" y="{H-B+24}" text-anchor="middle">{x:g}</text>')
 for y in yticks:s.append(f'<path d="M{L} {Y(y)} H{W-R}" stroke="#e3e8eb"/><text x="{L-12}" y="{Y(y)+5}" text-anchor="end">{y:g}</text>')
 s.append(f'<rect x="{L}" y="{T}" width="{W-L-R}" height="{H-T-B}" fill="none" stroke="#4c555b"/><text x="{(L+W-R)/2}" y="{H-12}" text-anchor="middle">{E(xlabel)}</text><text transform="translate(23 {(H+T-B)/2}) rotate(-90)" text-anchor="middle">{E(ylabel)}</text>')
 for i,h in enumerate(series):
  pts=' '.join(f'{X(x):.3f},{Y(y):.3f}' for x,y in h['points']);c=colors[i];dash=' stroke-dasharray="7 4"' if i==2 else ''
  s.append(f'<polyline points="{pts}" fill="none" stroke="{c}" stroke-width="2.7"{dash}/>')
  if dots:
   for x,y in h['points']:s.append(f'<circle cx="{X(x)}" cy="{Y(y)}" r="3.8" fill="white" stroke="{c}" stroke-width="2"/>')
  x=L+235*i;s.append(f'<line x1="{x}" x2="{x+35}" y1="30" y2="30" stroke="{c}" stroke-width="3"{dash}/><text x="{x+42}" y="35">{h["t"]} mm</text>')
 for x,label in markers:s.append(f'<path d="M{X(x)} {T} V{H-B}" stroke="#8a939a" stroke-dasharray="3 5"/><text x="{X(x)+5}" y="{T+18}" font-size="13">{E(label)}</text>')
 (ASSET/filename).write_text(''.join(s)+'</g></svg>\n',encoding='utf-8')
geo=[]
for t in (100,120,140):
 x=np.linspace(1.6,2.485,178);u=np.clip((x-2.15)/.2,0,1)
 geo.append({'t':t,'points':np.column_stack((x,100+(t-100)*(1-3*u*u+2*u*u*u))).tolist()})
plot('thickness.svg',(1.6,2.485),(90,150),[1.6,1.75,1.985,2.15,2.35,2.485],range(90,151,10),'径向坐标 r / m','法兰厚度 / mm',geo,[(1.75,'锚固线'),(1.985,'承压内缘')])
xvals=[x for h in profiles for x,y in h['points']];xl=math.floor(min(xvals)/100)*100;xh=math.ceil(max(xvals)/100)*100
plot('radial-stress.svg',(xl,xh),(-.5,.5),range(xl,xh+1,100),[-.5,-.25,0,.25,.5],'径向总正应力 σrr / MPa','归一化厚度 ζ/t',profiles,dots=True)
ys=[y for h in histories for x,y in h['points']];yl=math.floor(min(ys)/5)*5;yh=math.ceil(max(ys)/5)*5
plot('peak-history.svg',(0,80),(yl,yh),range(0,81,10),range(yl,yh+1,5),'地震历时 / s','全法兰重建等效应力峰值 / MPa',histories,[(28,'原结构控制时刻'),(43,'改进结构控制时刻')])
# Integrate reviewed draft, preserving existing result blocks, captions and tables.
original=MP.read_bytes();doc=json.loads(original);ch=next(c for c in doc['chapters'] if c['id']=='05');front=doc['chapters'][0];ch6=next(c for c in doc['chapters'] if c['id']=='06')
assert 'inner_ring_comparison_20261217' not in doc['online_revision']
write(OUT/'chapter05-before.json',copy.deepcopy(ch));oldids={b['id'] for c in doc['chapters'] for b in c['blocks']}
by={b['id']:b for c in doc['chapters'] for b in c['blocks']};changes=[];added=[];body=[];heads=[]
def block(i,t,kind='text',style='Normal'):return dict(id=i,kind=kind,style=style,text=t,has_math=False,has_media=False)
def patch(i,t):changes.append(dict(id=i,before=by[i]['text'],after=t));by[i]['text']=t
def add(b):
 assert b['id'] not in oldids
 body.append(b);added.append(b['id'])
def fig(i,t,f):
 return dict(**block(i,t,'figure','图题'),online_only=True,figure_asset='./thesis-figures/inner-ring-20261217/'+f,evidence_scope=dict(source_commit=SRC,source_data=str(ROOT),kind='actual exported-data or geometry plot'))
patch('adv31-ch5-4','5.4 内环局部加厚方案及响应比较')
patch('toc-adv31-ch5-4','　5.4 内环局部加厚方案及响应比较')
patch('adv31-ch5-4a','根据5.3节的内侧弯曲需求和外缘局部传力特征，设置不同内环厚度的对照模型，考察地震作用下的应力重分布、附加静力作用下的材料状态及增重代价。')
lines=(ROOT/'chapter54-draft.md').read_text().splitlines();i=0;n=0
def para(s):
 global n
 n+=1;add(block(f'ir17-para-{n}',s))
while i<len(lines):
 l=lines[i].strip();i+=1
 if not l or l.startswith('# '):continue
 if l.startswith('## 文献'):break
 if l.startswith('## '):
  title=l[3:];bid='ir17-h-'+re.match(r'5\.4\.(\d+)',title)[1];add(block(bid,title,'h3','论文二级标题'));heads.append((bid,title));continue
 if l.startswith('|'):
  tab=[]
  while True:
   if not re.fullmatch(r'\|[\s:|\-]+\|',l):tab.append([x.strip() for x in l[1:-1].split('|')])
   if i>=len(lines) or not lines[i].strip().startswith('|'):break
   l=lines[i].strip();i+=1
  n+=1;add(dict(**block(f'ir17-table-{n}','','table'),rows=tab));continue
 if re.match(r'表5-\d+',l):
  n+=1;add(block(f'ir17-caption-{n}',l,'caption'));continue
 l=l.replace('GB/T 1591—2018表7规定','GB/T 1591—2018[69]表7规定')
 if l.startswith('据此设置内环'):l='参考整体—局部两尺度结构研究[3]的组织方式，根据本文内侧控制区域设置内环局部加厚对照。'+l[l.index('原结构板厚'):]
 if l.startswith('质量按原实体网格'):
  para(l);add(fig('ir17-fig6','图5-6　内环局部加厚及径向平滑过渡参数','thickness.svg'));continue
 if l.startswith('表中路径穿过'):
  para(l);add(fig('ir17-fig7','图5-7　地震作用28 s时原控制板厚路径径向应力分布','radial-stress.svg'))
  add(block('ir17-section-result','由式（5-6）反算该路径单位宽度径向内力。100、120、140 mm方案的径向膜力分别为'+'、'.join(f"{v['radial_membrane_force_MN_per_m']:.3f}" for v in allres)+' MN/m，径向弯矩分别为'+'、'.join(f"{v['radial_moment_kNm_per_m']:.2f}" for v in allres)+' kN·m/m。改进构造的径向弯矩分别增加'+f"{allres[1]['radial_moment_increase_percent']:.2f}%和{allres[2]['radial_moment_increase_percent']:.2f}%，而表面线性弯曲应力降低。加厚改变局部刚度及内力分配，表面应力的降低并非来自弯矩需求的同步降低。"));continue
 if l.startswith('两种加厚方案的控制位置'):
  add(fig('ir17-fig8','图5-8　三种法兰构造的纯震保存场帧应力包络历程','peak-history.svg'));para(l)
  add(block('ir17-peak-result',f"全法兰保存场帧峰值相对原结构分别降低{allres[1]['peak_reduction_percent']:.2f}%和{allres[2]['peak_reduction_percent']:.2f}%。按各自采用的材料屈服参数归一化，三种构造的峰值与屈服参数之比分别为"+'、'.join(f"{v['peak_over_fy']:.4f}" for v in allres)+'，两种改进的控制值均接近295 MPa材料参数。综合评价采用局部需求、峰值迁移及增重，不以线性重建指标代替非线性承载力。'));continue
 if l.startswith('以减小原控制区'):
  add(block('ir17-modal-result','原结构、120 mm和140 mm方案平衡后前四阶频率分别为'+'；'.join('、'.join(f'{x:.5f}' for x in v['frequencies_Hz']) for v in allres)+f" Hz。相对原结构，两种加厚方案的前四阶排序频率最大相对变化分别为{allres[1]['max_first4_frequency_change_percent']:.3f}%和{allres[2]['max_first4_frequency_change_percent']:.3f}%，表明本组模型中局部加厚对低阶频率的影响较小。"));para(l);continue
 para(l)
assert len(heads)==4 and sum(b['kind']=='table' for b in body)==5
ix=ch['blocks'].index(by['adv31-ch5-4a']);ch['blocks'][ix+1:ix+1]=body
ix=front['blocks'].index(by['toc-adv31-ch5-4']);toc=[block('toc-'+i,'　　'+t) for i,t in heads];front['blocks'][ix+1:ix+1]=toc;added.extend(b['id'] for b in toc)
patch('adv31-ch5-5a','过渡法兰的扰动应力和重建总应力分别由外缘与内侧区域控制。内侧路径径向弯曲主要来自预应力及重力平衡态；外缘路径竖向压应力和径向—竖向剪应力的厚度变化明显。20 s直接动力试算在已选材料点显示塑性发展。纯震对照中，120 mm与140 mm内环加厚使原控制点应力分别降低25.39%和41.71%，全法兰重建峰值分别降低7.72%和7.64%，控制点移至锚固圈。120 mm方案附加质量较少，140 mm未进一步降低全法兰峰值，因而优先选择120 mm开展后续构造复核。')
patch('v31-con-fat','（4）代表性模态动力结果中，法兰风震组合作用扰动应力峰值为143.10 MPa。计入相应平衡态应力后，纯震及组合工况的重建峰值分别为318.469 MPa和343.466 MPa，控制位置移至内侧承压带。板厚分量表明内侧径向弯曲主要由预应力与重力平衡态形成，外缘表现出竖向压应力与径向—竖向剪应力的厚度变化。单风直接动力试算的已选材料点出现塑性增长。')
b=block('ir17-conclusion','（5）在相同纯震输入及各自平衡初态下，120 mm、140 mm内环方案使原控制点重建应力分别降至237.613 MPa、185.649 MPa，全法兰保存帧峰值分别为293.891 MPa、294.141 MPa。两者均发生控制位置转移；120 mm方案含筋束增重1.231 t，相比140 mm方案增重较少，且全法兰峰值未因进一步加厚而降低。以局部需求、整体峰值及附加质量综合比较，120 mm方案更适于后续构造复核。')
ch6['blocks'].insert(ch6['blocks'].index(by['b0798']),b);added.append(b['id'])
patch('b0799','后续研究可进一步建立与正式工程场地相对应的长周期地震情景，完善多阶模态与运行状态验证，并在实际连接构造及材料非线性条件下研究锚固圈、钢壁传力区和混凝土顶节的协同受力。已有内环加厚对照采用小变形模态动力及独立附加静力分析；进一步开展代表性风震组合作用下的非线性验证，可完善对加厚构造适用范围的认识。')
patch('b0139','以10 MW参考风力机与158 m钢—预应力混凝土混合塔筒组成的研究模型为对象，研究风荷载、地震作用及组合作用下的整体动力响应与过渡连接区受力。建立有限元模型，采用随机风场、整机气动计算和双水平地震动构建动力输入。30阶降阶计算包含两项风荷载工况、七项地震工况及十四项组合作用工况。相同评价时窗内，极端湍流风叠加CACS地震动后塔顶水平相对位移峰值由1.8267 m增至1.9180 m；叠加PFAS地震动后水平绝对加速度峰值由0.9325 m/s²增至1.0448 m/s²。过渡法兰纯震与风震组合工况的线性重建总应力峰值分别为318.469 MPa和343.466 MPa，控制位置位于内侧承压带。板厚分解揭示预应力及重力平衡态形成的内环径向弯曲需求。对比内环局部加厚至120 mm、140 mm的构造，在相同纯震输入下原控制点应力分别降低25.39%和41.71%，全法兰保存帧峰值分别降低7.72%和7.64%，控制位置转移至锚固圈。结合增重和外缘应力变化，优先选择120 mm作为后续构造复核方案。')
patch('b0142','A 10 MW reference wind turbine with a 158 m steel–prestressed concrete hybrid tower is investigated under wind, earthquake and combined actions. Turbulent inflow, turbine aerodynamic calculations and paired horizontal ground motions provide dynamic inputs to finite element models. The 30-mode reduced-order analyses comprise two wind-only, seven earthquake-only and fourteen combined cases. Within matched evaluation windows, the CACS record superposed on extreme turbulent wind increases peak horizontal relative displacement from 1.8267 to 1.9180 m; the PFAS record increases peak horizontal absolute acceleration from 0.9325 to 1.0448 m/s². The linearly reconstructed total von Mises stress peaks in the transition flange under earthquake-only and combined actions are 318.469 and 343.466 MPa, respectively, with the controlling points in the inner bearing region. Through-thickness decomposition identifies radial bending predominantly established in the prestress and gravity equilibrium state. Under the same earthquake input, increasing the inner-ring thickness to 120 and 140 mm reduces stress at the original controlling point by 25.39% and 41.71%, respectively. The corresponding saved-frame peaks over the flange decrease by 7.72% and 7.64%, with the controlling points shifting toward the anchorage ring. The 120 mm configuration is preferred for further structural assessment considering stress redistribution and added mass.')
ref=block('ir17-ref69','[69] 国家市场监督管理总局, 中国国家标准化管理委员会. 低合金高强度结构钢: GB/T 1591—2018[S]. 2018.');ref['source_urls']=[receipt['material_source']['url']]
ch6['blocks'].insert(ch6['blocks'].index(by['sec17-reference'])+1,ref);added.append(ref['id'])
doc['online_revision']['inner_ring_comparison_20261217']=dict(source_commit=SRC,parent_manuscript_sha256=hashlib.sha256(original).hexdigest(),source_archive_readback_run=50049883479,receipt=str(OUT/'independent_receipt.json'),added_block_ids=added,changed_text_ids=[c['id'] for c in changes],tables=['5-8','5-9','5-10','5-11','5-12'],figures=['5-6','5-7','5-8'],solver_invoked=False,scope='R4 same-condition earthquake and independent static comparisons')
doc['publication_state']['unresolved_required_research']=['formal multi-mode model and representative extended loading scenarios','nonlinear assessment and representative combined-action comparison of selected improved configuration','formal current Word/PDF edition']
doc['publication_state']['label_zh']='当前在线稿：已纳入内环改进地震与附加静力对照；历史Word/PDF为旧版。'
ids=[b['id'] for c in doc['chapters'] for b in c['blocks']];assert len(ids)==len(set(ids))
write(MP,doc);write(OUT/'chapter05-after.json',ch);write(OUT/'changed_blocks.json',changes)
# Update existing regression contracts to accept the documented additions, retaining the old data/figure checks.
q=Path('scripts/check-issue52-evidence-repair.cjs');s=q.read_text()
def repl(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
repl('const approvedAdded=new Set(','const inner=manuscript.online_revision.inner_ring_comparison_20261217;\nconst approvedAdded=new Set(')
repl('...(returned?.added_block_ids||[])','...(returned?.added_block_ids||[]),...(inner?.added_block_ids||[])')
repl('if(returned?.added_block_ids.includes(b.id)){','if(inner?.added_block_ids.includes(b.id)){assert.equal(b.evidence_scope.source_commit,inner.source_commit);}else if(returned?.added_block_ids.includes(b.id)){')
repl('assert.ok(by("adv31-ch5-4a").text.includes("不包含改进前后复算"));','assert.ok(inner&&by("adv31-ch5-4a").text.includes("内环厚度"));\nconst innerReceipt=j(inner.receipt);assert.equal(innerReceipt.results.length,3);assert.ok(innerReceipt.max_mises_abs_diff_MPa<1e-8&&innerReceipt.max_projection_abs_diff_MPa<1e-6);assert.equal(innerReceipt.results[1].peak_element,5233);assert.ok(by("ir17-conclusion").text.includes("1.231 t"));')
repl('assert.ok(by("b0799").text.includes("本研究仍须完成的核心任务"));','assert.ok(by("b0799").text.includes("代表性风震组合作用"));')
q.write_text(s)
status=Path('public/thesis-studio/review-status.json');v=rd(status);v.update(doc['publication_state']);write(status,v)
p=Path('public/thesis-studio/publication-status.js');s=p.read_text();old='隔离RNA、候选载荷与整塔动力响应采用不同验收范围，局部损伤和结构改进复算仍未完成。'
assert s.count(old)==1;p.write_text(s.replace(old,'第五章已纳入三种构造的纯震与附加静力对照；正式非线性及代表组合工况验证另按研究进度完善。'))
g=Path('research/wind-tower/governance/ADVISOR_18_REQUIREMENTS_20261215.md');s=g.read_text()
edits={
'02':'|02 结合部精细研究|M09|5.1–5.3|三类原生应力图、总应力及材料点、16条外缘路径和内侧路径已完成；纯震/组合重建峰值318.469/343.466 MPa|结合正式模型及扩展工况研究|阶段研究完成|实际构造与局部受力|',
'13':'|13 薄弱部位与破坏|M10|4.6、5.3|内侧承压带总应力控制、预应力弯曲及外缘直接动力塑性证据已辨识|正式非线性破坏与承载性能|已完成阶段控制机制分析|分层材料状态与控制部位|',
'14':'|14 针对性改进|M11|5.4|已建立100/120/140 mm内环对照，外缘不变，按厚板材料参数比较，选择120 mm优先复核|工程构造及后续验证|方案研究完成|具体参数与同条件比较|',
'15':'|15 改进验证|M11|5.4、6.1|两项完整纯震和三项独立静力对照已完成；120 mm原控制点降25.39%，全法兰峰值降7.72%，锚固圈控制转移|代表组合与正式非线性验证按总体路线继续|已完成纯震及静力阶段验证|真实对照、应力转移及增重|'}
for n,row in edits.items():
 s,num=re.subn(r'^\|'+n+r' .*\|$',row,s,flags=re.M);assert num==1,n
g.write_text(s+'\n2026-12-17更新：第5.4节已纳入Codex回传的实际R4地震与独立静力研究，原始证据及本轮独立复算见 manuscript-history/2026-12-17-inner-ring-study/ 与 2026-12-17-inner-ring-integration/。\n')
(OUT/'README.md').write_text(f'''# 内环改进对照正文整合

来源固定提交 {SRC}。已按实际CSV独立复算{selected_count}条等效应力、{path_count}条路径状态的六分量膜/弯曲/剩余投影，检查各81帧全法兰包络、预应力束力和独立静力增量。最大差分别为{max_vm:.3g}及{max_proj:.3g} MPa。

已写入5.4、表5-8～5-12、图5-6～5-8，更新摘要、目录、第六章及导师矩阵。径向膜力与弯矩比较按实际厚度由原生应力反算；GB/T 1591—2018表7（印刷第11页）实际核对315/295 MPa。未调用求解器、未重新打开ODB；四个原生包回读沿用50049883479通过记录。正式CDP预压支线不纳入R4改善率。

本轮当前正文SHA256：{sha(MP)}
''',encoding='utf-8')
print('INNER_RING_INTEGRATION_PASS',json.dumps({'verified_source_files':len(set(verified)),'max_mises_difference':max_vm,'max_projection_difference':max_proj,'results':allres,'new_blocks':len(added),'changed_text':len(changes),'manuscript_sha256':sha(MP)},ensure_ascii=False))
