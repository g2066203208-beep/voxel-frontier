"""Abaqus Python. Fixed site comparison, same wind time and same stress components."""
from pathlib import Path
import sys,csv,json,numpy as np
from odbAccess import openOdb
dest=Path(__file__).resolve().parent
sys.path.insert(0,str(dest.parents[2]/'solve'))
from extract import F,fields,save,site,vm
root=Path(sys.argv[1])
def inner(a,b):
    def dev(s):
        x=s.copy()
        x[:3]-=x[:3].mean()
        x[3:]*=np.sqrt(2.)
        return x
    return 1.5*np.dot(dev(a),dev(b))
out=[]
for mm,g in [(100,''),(120,'120')]:
    e=openOdb(path=str(root/('A'+g)/'cont.odb'),readOnly=True)
    w=openOdb(path=str(root/('B'+g)/'cont.odb'),readOnly=True)
    with np.load(str(root/('A'+g)/'post'/'gravity.npz'))as arr:base=arr[F]
    series={}
    for step,db,times in [('W24',w,[129,130]),('C24',w,[129,130]),('E07',e,[95,96,99,100])]:
        for t in times:
            f=db.steps[step].frames[t]
            assert float(f.frameValue)==t
            series[step,t]=fields(f)[F]
    with (dest/('field_'+str(mm)+'.csv')).open(encoding='utf8')as fp:
        ref={(int(r['onset_s']),int(r['wind_s'])):r for r in csv.DictReader(fp) if r['case']=='C24'}
    for t in (129,130):
        for start in (30,34):
            quake=series['E07',t-start]
            wind=series['W24',t]
            value=base+wind+quake
            if start==30:assert np.max(abs(value-base-series['C24',t]))<2e-5
            v=vm(value)
            assert abs(v.max()-float(ref[start,t]['plate_MPa']))<1.e-8
            for elem in (5005,5029):
                i=(elem-1)*8+6
                u=base[i]+wind[i];q=quake[i]
                a,b,c=inner(u,u),inner(q,q),2*inner(u,q)
                assert abs((a+b+c)-v[i]**2)<1.e-8
                data=dict(mm=mm,wind_t_s=t,onset_s=start,quake_t_s=t-start,site=site(i),controls_full_frame=int(i==int(v.argmax())),
                          vm_MPa=float(v[i]),wind_initial_sq_MPa2=float(a),quake_sq_MPa2=float(b),cross_MPa2=float(c))
                for label,s in [('initial',base[i]),('wind',wind[i]),('quake',q)]:
                    for component,x in zip(['11','22','33','12','13','23'],s):data[label+'_S'+component+'_MPa']=float(x)
                out.append(data)
    e.close();w.close()
save(dest/'fixed_site.csv',out)
