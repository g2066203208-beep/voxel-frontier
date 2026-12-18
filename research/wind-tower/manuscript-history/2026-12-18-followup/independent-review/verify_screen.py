"""Independent archive-screening and delivery checks; no Abaqus, no wave generation."""
from pathlib import Path
import csv,json,hashlib,itertools,math,re,zipfile
import numpy as np
from scipy.optimize import linprog,lsq_linear
from pypdf import PdfReader
R=Path.cwd();D=R/"research/wind-tower/manuscript-history/2026-12-18-followup";O=D/"independent-review"
def read(path):
    with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def jread(p):return json.loads(p.read_bytes())
def write(p,rows):
    with p.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
old=R/'public/thesis-studio/seismic-archive/second-suite/ordinary-rescreen'
site=read(D/'spec/site.csv');target=read(D/'spec/targets.csv');raw=read(D/'spec/raw_spectra.csv')
selection=read(R/'public/thesis-studio/seismic-archive/v7/selection.csv')
T1=float(site[0]['T1_s'])
def spec(rows,col):
    x=np.array([float(r['T_s']) for r in rows]);v=np.array([float(r[col]) for r in rows]);assert np.all(np.diff(x)>0)
    return x,v
records=[dict(id=r['id'],event=r['event'],group='v7',spec=spec([z for z in raw if z['eq']==r['id']],'RotD50')) for r in selection]
for r in jread(old/'rescreen.json')['records']:
    if not r['strict_screen']:continue
    k=r['event']+'_'+r['station'];records.append(dict(id=k,event=r['event'],group='historical_strict',spec=spec(read(old/('spec_'+k+'.csv')),'RotD50_PSA')))
assert len(records)==11
suites=[s for s in itertools.combinations(records,7) if len({r['event'] for r in s})==7]
assert len(suites)==52
saved=jread(O/'spectrum_screen.json')
def interp(r,t):return np.interp(t,*r['spec'])
upper=np.mean(sorted({ev:max(float(interp(r,T1)) for r in records if r['event']==ev) for ev in {r['event'] for r in records}}.values(),reverse=True)[:7])*5
assert abs(upper-saved['expanded_upper']['max_T1'])<1e-10
results=[]
for row in site:
    name=row['scenario'];rr=[v for v in target if v['scenario']==name and .1<=float(v['T_s'])<=9]
    t=np.array([float(v['T_s']) for v in rr]);tar=np.array([float(v['CD_target']) for v in rr]);target_T1=float(row['CD_at_T1'])
    weight=np.where((t>=5)&(t<=8),1.8,1.0);best=None;best_ls=None
    for s in suites:
        B=np.column_stack([interp(r,t)/(7*tar) for r in s])
        # Solve the exact linear minimax problem on the archived discrete grid:
        #  -e <= B a - 1 <= e, 0.5 <= a_i <= 5.
        constraints=np.vstack([np.column_stack([B,-np.ones(len(t))]),np.column_stack([-B,-np.ones(len(t))])])
        lp=linprog(np.r_[np.zeros(7),1.],A_ub=constraints,b_ub=np.r_[np.ones(len(t)),-np.ones(len(t))],bounds=[(.5,5)]*7+[(0,None)],method='highs')
        assert lp.success,lp.message
        e=np.max(np.abs(B@lp.x[:7]-1));assert abs(e-lp.x[-1])<1e-7
        ls=lsq_linear(B*weight[:,None],weight,bounds=(.5,5),tol=1e-12)
        wrms=float(np.sqrt(np.mean(((B@ls.x-1)*weight)**2)))
        if best_ls is None or wrms<best_ls:best_ls=wrms
        if best is None or e<best['minimax_error']:
            best=dict(scenario=name,period_points=len(t),target_T1_m_s2=target_T1,upper_T1_ratio=upper/target_T1,minimax_error=float(e),minimax_T1_ratio=float(np.mean([interp(r,T1)*a for r,a in zip(s,lp.x[:7])])/target_T1),rms=float(np.sqrt(np.mean((B@lp.x[:7]-1)**2))),scales=';'.join(f'{a:.10f}' for a in lp.x[:7]),record_ids=';'.join(r['id'] for r in s),within_20pct_grid=bool(e<=.2+1e-8))
    ref=next(z for z in saved['fits'] if z['scenario']==name)
    assert abs(best_ls-ref['expanded_best_weighted_ls']['weighted_rms'])<1e-6,(name,best_ls,ref)
    best['ls_reproduction_abs_error']=abs(best_ls-ref['expanded_best_weighted_ls']['weighted_rms'])
    results.append(best);print(name,best['minimax_error'],best['minimax_T1_ratio'],best['within_20pct_grid'],flush=True)
write(O/'minimax_screen.csv',results)
# Inspect final native records, not ODB reopening.
N=D/'native/results'
native={}
for k in ['Flat','Fine','Both','Cut']:
    r=[x for x in read(N/(k+'.csv')) if x['step']=='PT'][-1];assert float(r['t'])==1
    native[k]=dict(pt_end=float(r['t']),bottom_reaction_MN=float(r['btm_R_MN']),net_reaction_MN=float(r['sumRF_MN']))
for k,original in [('N100','C100'),('N120','C')]:
    g=read(N/(k+'_native.csv'))[-1];pt=[r for r in read(N/(k+'_native.csv')) if r['step']=='PT_BALANCE'][-1];assert float(g['t'])==float(pt['t'])==1
    assert jread(N/(k+'_native.json'))['sta_complete']
    base=jread(D.parent/'2026-12-18-native-i9/data'/(original+'.json'))['static_PEEQ']
    native[k]=dict(PEEQ=float(g['all_PEEQ']),drop_pct=100*(1-float(g['all_PEEQ'])/base),anchor_points=int(g['anchor_PEEQ_gt1e8']),all_points=int(g['all_PEEQ_gt1e8']),preload_net_reaction_N=float(pt['totalRF_MN'])*1e6,gravity_reaction_MN=float(g['totalRF_MN']))
    assert abs(native[k]['preload_net_reaction_N'])<2 and native[k]['anchor_points']==288
br=read(N/'Bridge_native.csv')[-1];assert not jread(N/'Bridge_native.json')['sta_complete']
native['Bridge']=dict(pt_end=float(br['t']),COPEN_mm=1000*float(br['COPEN']),DAMAGET=float(br['DAMAGET']),completed=False)
# Verify immutable binary deliveries against the published receipts and count structure;
# this does not perform page-by-page visual review.
docverify=jread(D/'document/verification.json')
docs={}
for name,info in docverify['files'].items():
    p=R/'public/thesis-studio/editor-data'/name if name.endswith('.json') else D/'deliver'/name
    actual=sha(p);same=actual==info['sha256'] and p.stat().st_size==info['size']
    docs[name]=dict(actual_sha256=actual,actual_bytes=p.stat().st_size,byte_match=same)
    if name.endswith('.pdf'):
        count=len(PdfReader(p).pages);docs[name]['pages']=count;assert count==info['pages']
    elif name.endswith(('.docx','.pptx')):
        with zipfile.ZipFile(p) as z:
            assert z.testzip() is None
            if name.endswith('.pptx'):
                count=sum(bool(re.fullmatch(r'ppt/slides/slide\d+\.xml',v)) for v in z.namelist())
                notes=sum(bool(re.fullmatch(r'ppt/notesSlides/notesSlide\d+\.xml',v)) for v in z.namelist())
                docs[name].update(slides=count,speaker_notes=notes);assert count==info['slides'] and notes==info['speaker_notes']
            else:
                import xml.etree.ElementTree as ET
                ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main','m':'http://schemas.openxmlformats.org/officeDocument/2006/math'}
                x=ET.fromstring(z.read('word/document.xml'))
                for key,tag in [('oMath','m:oMath'),('drawing','w:drawing'),('tbl','w:tbl')]:
                    count=len(x.findall('.//'+tag,ns));docs[name][key]=count;assert count==info[key]
    # JSON is text; record actual bytes and cross-check block count even if line endings differ.
    if name.endswith('.json'):
        m=jread(p);blocks=[x for c in m['chapters'] for x in c['blocks']];assert len(blocks)==len({x['id'] for x in blocks})==997
        docs[name]['blocks']=len(blocks)
    else:assert same,name
receipt=dict(suite_count=len(suites),records=len(records),T1_s=T1,upper_T1_m_s2=float(upper),native=native,documents=docs,scope='Independent archived-spectrum LP and CSV / delivery-byte checks; no new waveforms, no ODB open, no Abaqus, no visual or Office review.')
(O/'verification.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
print(json.dumps(receipt,indent=2),flush=True)
