"""Conditional, same-EQ07 linear transformations of full six-component fields.
No independent solves. Run after extract.py using Abaqus Python and the same archived input scales."""
import json,hashlib,sys,csv
import numpy as np
from pathlib import Path as P
here=P(__file__).resolve().parent
sys.path.insert(0,str(here))
from extract import fields,site,vm,save,F,openOdb
def run(root,wd,tag,scales):
    src=P(scales)
    assert hashlib.sha256(src.read_bytes()).hexdigest()=='a07e94a666aacc1d6f2f01183360d79f5d59b3fd6294344a0fac8470d89a3d28'
    defined={r['scenario']:float(r['raw_scale']) for r in csv.DictReader(src.open(encoding='utf-8-sig')) if r['eq']=='EQ07' and r['branch']=='CD' and r['inside_research_bounds']=='True'}
    ratios={k:defined[k]/defined['I7R']for k in ['I6D','I7D','I8D','I7F','I7R']}
    section='A120' if tag.endswith('120') else 'A'
    base=np.load(str(wd/'post/gravity.npz'))
    g=base[F]
    ref=np.load(str(root/section/'post/gravity.npz'))
    assert abs(g-ref[F]).max()<1.e-5
    rr=np.hypot(base['xyz'][:,0],base['xyz'][:,2])
    zones={'all':np.arange(len(rr)),'outer':np.where(rr>=2.35)[0],'anchor':np.where(abs(rr-1.75)<=.05)[0]}
    db=openOdb(path=str(wd/'cont.odb'),readOnly=True)
    e=db if tag.startswith('A') else openOdb(path=str(root/section/'cont.odb'),readOnly=True)
    def sigma(st,i):
        frame=st.frames[i]
        assert abs(frame.frameValue-(st.timePeriod if i==len(st.frames)-1 else i))<.00005
        return fields(frame)[F]
    es=e.steps['E07']
    assert len(es.frames)==250
    qw=np.empty((250,55296,6),dtype=np.float32)
    for i in range(250):qw[i]=sigma(es,i)
    rows=[];checks=[]
    winds=['00','19','09'] if tag.startswith('A') else ['15','24']
    for speed in winds:
        if speed!='00':
            wind=db.steps['W'+speed];comb=db.steps['C'+speed]
            assert len(wind.frames)==len(comb.frames)==280
        maximum=0.;norm=0.;maxvm=0.
        for i in range(250):
            earth=qw[i].astype(float)
            t=round(float(es.frames[i].frameValue),3)
            w=sigma(wind,i+30) if speed!='00' else np.zeros_like(earth)
            c=sigma(comb,i+30) if speed!='00' else earth
            maximum=max(maximum,float(np.max(abs(c-w-earth))))
            norm=max(norm,float(np.max(abs(c))))
            for name,k in ratios.items():
                val=vm(g+w+k*earth)
                if name=='I7R':maxvm=max(maxvm,float(np.max(abs(vm(g+c)-val))))
                row=dict(scenario=name,wind_id=speed,phase_s=t,relative_scale=k)
                for zone,mask in zones.items():
                    j=mask[np.argmax(val[mask])]
                    row[zone+'_MPa']=float(val[j]);row[zone+'_site']=site(int(j))
                rows.append(row)
        checks.append(dict(id=speed,component_error_MPa=maximum,ref_abs_MPa=norm,ratio=maximum/norm,max_mises_error_MPa=maxvm))
        print('complete',tag,speed,checks[-1],flush=True)
    if e is not db:e.close()
    db.close()
    save(wd/'post/intensity_check.csv',checks)
    save(wd/'post/intensity.csv',rows)
    assert all(z['ratio']<.0001 for z in checks)
if __name__=='__main__':
    root=P(sys.argv[1]).resolve()
    run(root,root/sys.argv[2],sys.argv[2],sys.argv[3])
