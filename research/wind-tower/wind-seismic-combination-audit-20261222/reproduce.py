"""Reproduce the 24 archived response diagnostics; no solver. Pass path to new21 from pinned source commit."""
import csv,math,sys
from pathlib import Path
from collections import defaultdict
root=Path(sys.argv[1])
files=['sections/A_frames.csv','sections/A120_frames.csv','sections/B_frames.csv','sections/B120_frames.csv','rated/results/sections.csv']
vals=defaultdict(list)
for f in files:
    rated=f.startswith('rated')
    with (root/f).open(encoding='utf-8-sig',newline='') as fp:
        for row in csv.DictReader(fp):
            mm=int(row['mm']) if rated else (120 if '120' in f else 100)
            case=row['case']
            if rated and case=='E07':continue
            prefix='' if rated else 's'
            v=[float(row[prefix+side+'_M'+axis+'_MNm']) for side in ('CT','S') for axis in ('x','z')]
            vals[mm,case].append((float(row['phase_s']),v))
out=[]
for mm in (100,120):
    for code,speed in zip(('09','11','15','19','24'),(9.343881,11.4,15,19.20214,24)):
        for level in (('R','F') if code=='11' else ('R',)):
            for j,section in ((0,'concrete+tendon'),(2,'steel')):
                w,e,c=(vals[mm,case] for case in ('W'+code,'E07',('F' if level=='F' else 'C')+code))
                assert len(w)==len(e)==len(c)==250
                base=e[0][1][j:j+2]
                def delta(a,k=1):return [(x-b)*k for x,b in zip(a[j:j+2],base)]
                norm=lambda a:math.hypot(*a)
                dot=lambda a,b:sum(x*y for x,y in zip(a,b))
                scale=.15483617069309716 if level=='F' else 1
                W=E=C=residual=0
                for (tw,vw),(te,ve),(tc,vc) in zip(w,e,c):
                    assert max(abs(tw-te),abs(tc-te))<1e-5
                    x,y,z=delta(vw),delta(ve,scale),delta(vc)
                    residual=max(residual,*[abs(ci-wi-ei) for ci,wi,ei in zip(z,x,y)])
                    W=max(W,norm(x));E=max(E,norm(y))
                    if norm(z)>C:
                        C=norm(z);at=tc;wp=100*dot(x,z)/C**2;ep=100*dot(y,z)/C**2
                assert residual<3e-6
                total=W+E;srss=math.hypot(W,E)
                out.append(dict(thickness_mm=mm,wind_mps=speed,level='legacy_frequent' if level=='F' else 'legacy_rare',section=section,W_MNm=W,E_MNm=E,C_MNm=C,sum_MNm=total,srss_MNm=srss,sum_075_MNm=.75*total,eta=C/total,psi_eq_fixed1=(C-E)/W,peak_t_after_eq_s=at,wind_projection_share_pct=wp,earthquake_projection_share_pct=ep,max_component_residual_MNm=residual,SRSS_error_pct=100*(srss/C-1),sum_error_pct=100*(total/C-1),sum_075_error_pct=100*(.75*total/C-1)))
assert len(out)==24
published=list(csv.DictReader((Path(__file__).parent/'response_combination_coefficients.csv').open()))
assert len(published)==24
for a,b in zip(out,published):
    for k,x in a.items():
        if isinstance(x,(int,float)):assert math.isclose(x,float(b[k]),abs_tol=1e-9,rel_tol=1e-9),(k,x,b[k])
        else:assert x==b[k]
print('24 rows match published data. No solver called.')
