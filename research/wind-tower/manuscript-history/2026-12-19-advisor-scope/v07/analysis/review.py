"""python review.py <repo> [backup root]. Reads existing CSV exports, no solver needed."""
from pathlib import Path
import sys,csv,hashlib,math,json
out=Path(__file__).resolve().parent
roots=list(map(Path,sys.argv[1:]))
history=Path("research/wind-tower/manuscript-history")
base=history/"2026-12-19-advisor-scope"
sha={}
def read(path):
    f=next(root/path for root in roots if (root/path).is_file())
    sha[path.as_posix()]=hashlib.sha256(f.read_bytes()).hexdigest()
    with f.open(encoding="utf-8-sig",newline="") as stream:
        return list(csv.DictReader(stream))
def save(name,rows):
    with (out/name).open("w",encoding="utf8",newline="") as stream:
        w=csv.DictWriter(stream,fieldnames=rows[0].keys())
        w.writeheader();w.writerows(rows)
cuts={}
for tag in 'WEC':
    data=read(base/'global/data'/(tag+'_cuts.csv'))
    cuts[tag]={}
    for row in data:
        phase=int(row['phase_s'])
        assert float(row['time_s'])==phase+(0 if tag=='E' else 30)
        m=complex(float(row['dM1_MNm']),float(row['dM3_MNm']))
        assert abs(abs(m)-float(row['dM_MNm']))<1e-8
        cuts[tag][float(row['cut_m']),phase]=m
    assert len(cuts[tag])==len(data)==2480
phaseRows=[]
for z,t in sorted(cuts['C']):
    a,b,c=[cuts[tag][z,t] for tag in 'WEC']
    phaseRows.append(dict(cut_m=z,wind_s=t+30,quake_s=t,W_MNm=abs(a),E_MNm=abs(b),C_MNm=abs(c),cosine=(a*b.conjugate()).real/abs(a)/abs(b) if abs(a*b)>1e-15 else '',pct=100*(abs(c)/abs(a)-1),residual_MNm=abs(c-a-b)))
rmax=max(r['residual_MNm'] for r in phaseRows)
assert rmax<4e-6
save('selected_phases.csv',[r for r in phaseRows if r['cut_m'] in [.455,58.695,62.335,87.815,109.55] and r['wind_s'] in [57,60]])
peaks=[]
for z in sorted(set(k[0] for k in cuts["C"])):
    w,c=[max((abs(cuts[tag][z,t]),t+30) for t in range(80)) for tag in 'WC']
    peaks.append(dict(cut_m=z,W_peak_MNm=w[0],W_s=w[1],C_peak_MNm=c[0],C_s=c[1],pct=100*(c[0]/w[0]-1)))
assert sum(i["pct"]>0 for i in peaks)==14
save('cut_check.csv',peaks)
sources={r['file']:r['sha256'] for r in read(base/'audit/flange_sources.csv')}
def load(tag,th):
    if tag=='E':
        file=history/('2026-12-17-flange-return/EQ04_frame_extrema.csv' if th==100 else '2026-12-17-inner-ring-study/EQ04_native/120_response.csv')
        col='total_max_mises_MPa' if th==100 else 'flange_MPa'
    else:
        file=history/'2026-12-18-native-i9/data'/(tag+('100' if th==100 else '')+'.csv')
        col='flange'
    rows=read(file)
    assert sha[file.as_posix()]==sources[file.name]
    rows=[r for r in rows if int(r.get('frame',0))>=0]
    return [(float(r['time_s' if tag=='E' else 't']),float(r[col]),r) for r in rows]
frameRows=[]; detail=[]; result={}
for tag in 'WEC':
    a,b=[load(tag,t) for t in [100,120]]
    assert len(a)==len(b)==(81 if tag=='E' else 111)
    assert min(y[0]-x[0] for x,y in zip(a,a[1:]))>0
    for (t,x,u),(t2,y,v) in zip(a,b):
        assert abs(t-t2)<1e-5 and y<x
        frameRows.append(dict(tag=tag,t_s=t,base_MPa=x,IR120_MPa=y,ratio100=x/315,ratio120=y/295,ratio_change_pct=100*(315*y/(295*x)-1)))
        if tag!='E' and t==57:
            for zone in ['flange','anchor','outer']:
                x,y=float(u[zone]),float(v[zone])
                def ip(r):return r[zone+'_el']+'/IP'+r[zone+'_ip']
                if zone!='flange':assert ip(u)==ip(v)
                detail.append(dict(tag=tag,t_s=t,zone=zone,base_id=ip(u),IR120_id=ip(v),base_MPa=x,IR120_MPa=y,change_pct=100*(y/x-1),ratio100=x/315,ratio120=y/295,ratio_change_pct=100*(315*y/(295*x)-1)))
    rr=[r for r in frameRows if r['tag']==tag]
    result[tag]=dict(higher_at_s=[r['t_s'] for r in rr if r['ratio_change_pct']>0],max_change_pct=max(r['ratio_change_pct'] for r in rr),peak_ratio_change_pct=100*(max(r['ratio120'] for r in rr)/max(r['ratio100'] for r in rr)-1))
assert [len(result[t]['higher_at_s']) for t in "WEC"]==[6,0,5]
save('flange_frame_check.csv',frameRows)
save('regions_57s.csv',detail)
result.update(cuts=len(phaseRows),max_residual_MNm=rmax,sources=sha)
(out/'review_checks.json').write_text(json.dumps(result,indent=2),encoding='utf8')
print(len(frameRows),rmax)
