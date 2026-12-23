"""Peak total principal stresses at C31 integration points, not cracking or damage."""
from pathlib import Path as P
import numpy as np,sys,re,json
here=P(__file__).resolve().parent
sys.path.insert(0,str(here))
from compare_results import series,save
def audit(wd,out,group):
    peak=series(out/'peaks.csv')
    rows=[]
    for tag,thick in [(group,'100'),(group+'120','120')]:
        path=wd/tag
        s=(path/'run.inp').read_text('ascii')
        part=s.split('*Part, name=CSEG_31\n')[1].split('*End Part')[0]
        assert '*Solid Section, elset=SET_ALL, material=C65' in part
        mat=s.split('*Material, name=C65')[1].split('*Material,')[0]
        assert '*Elastic' in mat and '*Plastic' not in mat and '*Concrete' not in mat
        node={int(t[0]):np.array(t[1:],float) for t in [x.split(',') for x in part.split('*Node\n')[1].split('*')[0].strip().splitlines()]}
        el=np.asarray([x.split(',')for x in part.split('*Element, type=C3D8R\n')[1].split('*')[0].strip().splitlines()],int)
        assert np.array_equal(el[:,0],np.arange(1,385))
        mid=np.array([[node[k] for k in row]for row in el[:,1:]]).mean(axis=1)+np.array([0.,109.2,0.])
        z=np.load(path/'post/section_fields.npz')
        for key in [k[:-2]for k in z.files if k.endswith('_t')]:
            t=z[key+'_t'];ix=t>=(0. if key=='E07' else 30.)
            y=z['g_C']+z[key+'_C'][ix]
            assert y.shape==(250,384,6)
            stress=y[:,:,[0,3,4,3,1,5,4,5,2]].reshape(250,384,3,3)
            val=np.linalg.eigvalsh(stress)
            known=next(r for r in peak if r['case']==key and r['mm']==thick)
            for which,j in [('max',2),('min',0)]:
                i,k=np.unravel_index(getattr(val[:,:,j],'arg'+which)(),val[:,:,j].shape)
                v=val[i,k,j]
                assert abs(float(known['c31_S'+which+'_MPa'])-v)<1e-6
                rows.append(dict(mm=thick,case=key,principal=which,value_MPa=v,t_s=t[ix][i],element=k+1,ip=1,x_m=mid[k,0],elevation_m=mid[k,1],z_m=mid[k,2],radius_m=np.hypot(mid[k,0],mid[k,2]),**{name:float(z)for name,z in zip(('S11','S22','S33','S12','S13','S23'),y[i,k])}))
    save(out/'crown.csv',rows)
if __name__=='__main__':audit(P(sys.argv[1]),here.parent/('results'+sys.argv[2]),sys.argv[2])
