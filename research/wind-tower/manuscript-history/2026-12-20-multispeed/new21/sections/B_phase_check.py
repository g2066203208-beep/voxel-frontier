"""B only. Use the completed A pure-earthquake step to test every vector and phase."""
from pathlib import Path as P
import json,csv,sys
import numpy as np
OUT=P(__file__).resolve().parent
sys.path.insert(0,str(OUT))
from section import sha,geometry,integrate,mag,table,NAMES
from pair import read
def doc(p):return json.loads(p.read_bytes())
def verify(root,model):
    other='A'+model[1:]
    a=root/other;b=root/model
    a_meta=doc(a/'model.json');b_meta=doc(b/'model.json')
    for k in ['structure','quake','cloads','dt_s','thickness_mm']:
        assert a_meta[k]==b_meta[k]
    for x in (a,b):
        assert sha(x/'post/section_fields.npz')==doc(OUT/(x.name+'_check.json'))['npz_sha256']
    assert doc(a/'post/initial.json')==doc(b/'post/initial.json') or np.allclose(
        doc(a/'post/initial.json')['modes_Hz'],doc(b/'post/initial.json')['modes_Hz'],atol=1e-6,rtol=1e-5)
    st,geo=geometry(b/'run.inp')
    totals=read(model);rows=[];check={}
    with np.load(a/'post/section_fields.npz',allow_pickle=False) as u,np.load(b/'post/section_fields.npz',allow_pickle=False) as v:
        assert 'E07_t' not in v and 'E07_t' in u
        assert all(np.array_equal(u['g_'+k],v['g_'+k]) for k in 'CST')
        time=u['E07_t']
        e=integrate(st,{k:u['E07_'+k] for k in 'CST'})
        g=integrate(st,{k:u['g_'+k][None] for k in 'CST'})
        for wind in ['15','24']:
            d={}
            for prefix in ['W','C']:
                key=prefix+wind
                assert mag(v[key+'_t'][30:]-30-time)<3e-5 and len(time)==250
                d[prefix]=integrate(st,{k:v[key+'_'+k][30:] for k in 'CST'})
            W=d['W'];C=d['C']
            case='C'+wind
            controls={}
            for k in ['C','S','CT','T']:
                res=C[k]-W[k]-e[k]
                raw=np.max(abs(res),axis=0)
                refs=np.max(abs(e[k]),axis=0)
                qmax=max(refs[[0,2]]);mmax=max(refs[[3,5]])
                controls[k]=dict(max_abs_error_by_component=dict(zip(NAMES,raw.tolist())),
                    horizontal_force_relative=mag(res[:,[0,2]])/qmax if qmax else None,
                    bending_relative=mag(res[:,[3,5]])/mmax)
                assert controls[k]['bending_relative']<.001 and (qmax==0 or controls[k]['horizontal_force_relative']<.001)
            check[case]=controls
            for measure in ('plate_MPa','sCT_M_MNm','sS_M_MNm','sCT_Q_MN','sS_Q_MN'):
                ix=int(totals[case][measure].argmax())
                vals=totals[case]
                z={}
                for s in ['S','CT']:
                    mb=W[s][ix,[3,5]];mq=e[s][ix,[3,5]];a0=g[s][0,[3,5]]
                    norm=np.linalg.norm
                    Wm,Em=norm(mb),norm(mq)
                    z[s+'_M0x']=a0[0];z[s+'_M0z']=a0[1]
                    z[s+'_wind_dM']=Wm;z[s+'_earthquake_dM']=Em
                    z[s+'_cos']=mb@mq/(Wm*Em) if Em*Wm>1e-10 else None
                    z[s+'_wind_total_M']=norm(a0+mb)
                    z[s+'_combined_M']=norm(a0+C[s][ix,[3,5]])
                    z[s+'_combined_Q']=vals['s'+s+'_Q_MN'][ix]
                    assert abs(z[s+'_combined_M']-vals['s'+s+'_M_MNm'][ix])<1e-6
                rows.append(dict(model=model,case=case,select=measure,phase_s=vals['phase_s'][ix],
                    t_s=vals['t_s'][ix],plate_MPa=vals['plate_MPa'][ix],**z))
    return dict(earthquake_source=other,steps=check),rows
def main(root):
    tests={};rows=[]
    for label in ['B','B120']:
        tests[label],r=verify(root,label);rows+=r
    table(OUT/'B_phases.csv',rows)
    (OUT/'B_signed.json').write_text(json.dumps(tests,indent=2,allow_nan=False)+'\n',encoding='utf8')
if __name__=='__main__':
    assert __debug__
    main(P(sys.argv[1])/'FE21')
