"""Build a self-contained, offline review of existing Viewer images without modifying pixels or launching a solver."""
from pathlib import Path as P
import hashlib,csv,json,base64,sys
from collections import Counter
root=P(sys.argv[1]) if len(sys.argv)>1 else P('D:/WT52/I8R/NEW21_pilot_20261226')
b=P(sys.argv[2]) if len(sys.argv)>2 else P('D:/WT52/Bearing112_Review_20261229')
out=P(sys.argv[3]) if len(sys.argv)>3 else P.cwd()
n=root/'section7_native_20261229';a=root/'section7_numeric_20261229';e=b/'edge6';j=root/'joint109_native_maps_20261229';r=root/'radial280_20261229'
def digest(t):return hashlib.sha256(t).hexdigest()
def table(p):return list(csv.DictReader(p.open(encoding='utf-8-sig')))
def load(p):return json.loads(p.read_text('utf8'))
def key(arr,k):return {x[k]:x for x in arr}
def close(u,v):assert abs(float(u)-float(v))<1e-6,(u,v)
info=load(n/'images.json');stat=load(n/'checks.json')
assert stat['status']=='PASS' and stat['common_1x_maps']==14 and len(info)==14
img={};numbers={};manifest={}
def add(label,f,h=None):
 t=f.read_bytes()
 assert t.startswith(b'\x89PNG') and (h is None or digest(t)==h)
 img[label]='data:image/png;base64,'+base64.b64encode(t).decode()
 manifest[label]=dict(file=f.name,bytes=len(t),sha256=digest(t))
models=['P99','A100','P101','EC31_99','EC31_101','ES01_99','ES01_101']
num=key(table(a/'model_inputs.csv'),'case')
disp={(x['case'],x['stage']):x for x in table(a/'section_arms.csv')}
stress={(x['case'],x['stage']):x for x in table(a/'fixed_locations.csv')}
flex=key(table(a/'slide_at_59p25.csv'),'case')
ctrl=key(table(a/'slide_individual_peaks.csv'),'case')
pts={(z['case'],z['step'],int(z['node'])):1000*float(z['U2_m']) for z in table(n/'nodes.csv') if z['instance']=='FLANGE_SOLID-1'}
records=[]
for v in info:
 k=v['case'];s=v['step'];alias='P100' if k=='A100' else k
 assert k in models and v['scale']==1 and v['component']=='U2' and v['unit']=='m'
 assert all(v[key]==info[0][key] for key in ['min_m','max_m','cameraPosition','cameraTarget','width','height'])
 tag=str(models.index(k))+('a' if s=='PT_BALANCE' else 'b')
 add(tag,n/v['file'],v['sha256'])
 inn,mid,ext=[pts[k,s,q] for q in (1,1297,2377)]
 close(mid-inn,disp[alias,s]['D_mm']);close(ext-inn,disp[alias,s]['across_entire_plate_mm'])
 numbers[tag]=[inn,mid,ext,ext-inn,mid-inn,float(stress[alias,s]['C31_S22_e162ip1_MPa'])]
 records.append([k,s,tag])
assert len(numbers)==14
eq=[];params=[]
for k in models:
 alias='P100' if k=='A100' else k
 eq.append([float(flex[alias][m]) for m in ['S01_VM_MPa','inner_VM_MPa','outer_VM_MPa','C31_P1_MPa','PT_sum_MN']])
 params.append([float(num[alias][m]) for m in ['PT_input_MPa','concrete_E_GPa','steel_E_GPa']])
assert len({u['WE_loading_sha256'] for u in num.values()})==1
assert len([x for x in table(n/'field_coverage.csv') if x['step']=='WE_114_D05' and x['complete']=='True'])==4
assert all(x['case']=='A100' for x in table(n/'field_coverage.csv') if x['step']=='WE_114_D05' and x['complete']=='True')
for lab,ff in [('first',b/'native/original/initial_geometry.png'),('four',e/'hole_finite.png'),('six',e/'hole_six.png'),('s6',e/'native/six/section_020.png')]:add(lab,ff)
summ=key(table(b/'results/summary.csv'),'case')
gaps=[]
for m in ['original','elastic','finite','finite_elastic']:
 add('u'+m,b/'native'/m/'section_020.png');gaps.append(float(summ[m]['max_mm']))
assert all(z['max_mm']==0 and z['min_mm']==0 for z in load(b/'results/initial.json'))
for y in ['56','70']:
 for p in ['COPEN','CPRESS']:add(y+p,j/('GAP'+y+'_'+p+'_022.png'))
for k,f in [('normal','A100'),('trial','F103844')]:add(k,r/(f+'_WE_D05_59p25_r280.png'))
edge=table(e/'summary.csv');ep=[[float(x['四节点']),float(x['六节点']),float(x['幅值变化率（%）'])] for x in edge]
close(ep[0][0],gaps[2])
assert round(ep[3][2],2)==128.51
dimg=load(n/'dynamic_image.json')[0];add('delta',n/dimg['file'],dimg['sha256'])
for x in load(root/'response_images_20261229'/'maps.json'):
 if x['name'] in ['C65_principal.png','C70_principal.png']:
  add(x['name'].split('_')[0],root/'response_images_20261229'/x['name'],x['sha256'])
p=sensdir=b/'pt_sensitivity'
report=load(P(__file__).with_name('prestress112_verified.json') if P(__file__).with_name('prestress112_verified.json').exists() else P('archive20261229/prestress112_verified.json'))
ps=table(p/'prestress_end.csv')
sens=key(table(p/'sensitivity.csv'),'metric')
pfiles=['section_020.png','FLANGE_COPEN_020.png','FLANGE_CPRESS_020.png','FLANGE_PEEQ_020_actual.png','SSEG_S_020.png','CSEG_S_020.png']
pnames=['max_mm','max_mm','max_MPa','flange_peeq','steel_mises_MPa','concrete_maxPrincipal_MPa']
pnew=[]
for idx,case in enumerate(['low','finite','high']):
 rootcase=(b if case=='finite' else p)/'native'/case
 assert ps[idx]['case']==case and float(ps[idx]['initial_MPa'])==[1267.2,1280.,1292.8][idx]
 assert load(rootcase/'section.json')['deformed_scale']==1
 for wi,fname in enumerate(pfiles):
  code='pt%d_%d'%(wi,idx)
  if idx==1 and wi==0:continue
  add(code,rootcase/fname,report['screens'][case+'/'+fname])
  manifest[code]['file']=case+'_'+fname
 pnew.append([float(ps[idx][name]) for name in pnames])
assert round(pnew[1][0],3)==round(gaps[2],3)
dpt=[[float(sens[name][k]) for k in ('high_percent','S')] for name in pnames]
for wi,name in enumerate(pnames):
 close(dpt[wi][1],(pnew[2][wi]-pnew[0][wi])/(.02*pnew[1][wi]))
 close(dpt[wi][0],100*(pnew[2][wi]/pnew[1][wi]-1))
for case in ('original','elastic','finite','finite_elastic'):
 manifest['u'+case]['file']=case+'_section_020.png'
manifest['s6']['file']='six_section_020.png'
for tag in ['56','70']:
 for field in ['COPEN','CPRESS']:
  assert tag+field in manifest
assert len({x['sha256'] for x in manifest.values()})==len(manifest)
data=dict(pt=pnew,ptdiff=dpt,values=numbers,params=params,eq=eq,edge=ep,gaps=gaps,images=img,source=manifest)
html=P(__file__).with_name('sections_view.template.html').read_text('utf8').replace('@@BUILD@@',json.dumps(data,ensure_ascii=False,separators=(',',':')))
out.mkdir(exist_ok=True)
dst=out/'钢混结合部_剖面与传力对照.html';dst.write_text(html,encoding='utf8')
print(len(img),dst.stat().st_size,digest(dst.read_bytes()))
(out/'native_images_index.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')