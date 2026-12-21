"""A series, fixed-point peak times. No solver. python phase.py D:/WT52/FE21"""
from pathlib import Path
import numpy as np
import sys,csv,hashlib,json
dst=Path(__file__).resolve().parent
ref=dst.parent/'resultsA'
def rows(p):
    with p.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def save(name,rr):
    with (dst/name).open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,list(rr[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rr)
def vm2(s):
    a,b,c,f,g,h=np.moveaxis(s,-1,0)
    return .5*((a-b)**2+(b-c)**2+(a-c)**2)+3*(f*f+g*g+h*h)
def site(i):return '%d/IP%d'%(i//8+1,i%8+1)
def coeff(p,q):
    def dev(v):return np.r_[v[:3]-np.mean(v[:3]),np.sqrt(2)*v[3:]]
    u,v=dev(p),dev(q)
    return 1.5*(u@u),3*(u@v),1.5*(v@v)
def main(base):
    ks={r['scenario']:r['raw_scale'] for r in json.loads((dst.parent/'seismic/inputs.json').read_bytes())['inputs'] if r['eq']=='EQ07'}
    levels={name:ks[name]/ks['I7R'] for name in ['I7F','I7D','I7R']}
    old={(r['mm'],r['wind'],r['scenario']):r for r in rows(ref/'strength_response.csv')}
    resolution={(r['mm'],r['case']):r for r in rows(ref/'resolution.csv')}
    peaks=[];samples=[];fixed=[];errors=[]
    for mm,model in [('100','A'),('120','A120')]:
        p=base/model/'post'
        sha=json.loads((ref/(mm+'_completion.json')).read_bytes())['history_sha256']
        def read(name):
            file=p/(name+'.npz')
            assert hashlib.sha256(file.read_bytes()).hexdigest()==sha[file.name]
            with np.load(file,allow_pickle=False) as d:return {k:d[k] for k in d.files}
        e=read('E07_hist')
        ids=e['ip_index']
        assert len(set(ids))==48
        gravity=read('gravity')
        assert np.array_equal(e['s0'],gravity['FLANGE_SOLID-1'][ids])
        q=e['ds']
        assert q.shape==(48,4981,6)
        loc=np.flatnonzero(ids==4992*8-1).item()
        x,y,z=gravity['xyz'][ids[loc]]
        for wind in ['09','19']:
            w=read('W'+wind+'_hist')
            c=read('C'+wind+'_hist')
            for h in [w,c]:
                assert np.array_equal(h['ip_index'],ids) and np.array_equal(h['s0'],e['s0'])
                assert np.max(abs(h['t'][600:]-30-e['t']))<3e-5
            t=np.round(w['t'][600:],3)
            assert np.allclose(t,np.r_[30+np.arange(4980)*.05,278.995],rtol=0,atol=1e-7)
            u=w['s0'][:,None,:]+w['ds'][:,600:]
            diff=np.max(abs(c['ds'][:,600:]-w['ds'][:,600:]-q))
            solved=np.sqrt(vm2(c['s0'][:,None,:]+c['ds'][:,600:]))
            err=np.max(abs(np.sqrt(vm2(u+q))-solved))
            assert diff<1e-5 and err<2e-5 and abs(solved.max()-float(resolution[mm,'C'+wind]['selected48_005s_MPa']))<1e-7
            errors.append(dict(mm=mm,wind=wind,component_max_abs_MPa=diff,vm_max_abs_MPa=err))
            for name,k in levels.items():
                a=old[mm,wind,name];assert abs(float(a['scale'])-k)<1e-12
                vm=np.sqrt(vm2(u+k*q))
                i,j=np.unravel_index(vm.argmax(),vm.shape)
                peaks.append(dict(mm=mm,wind=wind,scenario=name,k=k,probe48_MPa=vm[i,j],time_s=t[j],phase_s=round(t[j]-30,3),
                        site=site(ids[i]),all_coarse_MPa=a['all_MPa'],coarse_time_s=round(float(a['all_phase_s'])+30,3),coarse_site=a['all_site']))
                for ip,row in enumerate(vm):
                    j=row.argmax()
                    samples.append(dict(mm=mm,wind=wind,scenario=name,site=site(ids[ip]),peak_MPa=row[j],time_s=t[j]))
            for sec in [153.25,210.15]:
                j=np.flatnonzero(t==sec).item()
                A,B,C=coeff(u[loc,j],q[loc,j])
                v={key+'_MPa':np.sqrt(A+k*B+k*k*C) for key,k in levels.items()}
                assert abs(v['I7R_MPa']-solved[loc,j])<2e-5
                row=dict(mm=mm,wind=wind,site=site(ids[loc]),time_s=sec,phase_s=round(sec-30,3),X_m=x,Y_m=y,Z_m=z,
                    A_MPa2=A,B_MPa2=B,C_MPa2=C,wind_total_MPa=np.sqrt(A),**v)
                for label,a in [('initial',e['s0'][loc]),('wind',w['ds'][loc,600+j]),('quake',q[loc,j])]:
                    row.update({label+'_'+code+'_MPa':val for code,val in zip(['11','22','33','12','13','23'],a)})
                fixed.append(row)
    save('peaks48.csv',peaks)
    save('every_probe.csv',samples)
    save('two_times.csv',fixed)
    save('checks.csv',errors)
if __name__=='__main__':main(Path(sys.argv[1]))
