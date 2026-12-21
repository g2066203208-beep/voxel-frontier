"""Assess saved-field resolution with fixed location histories. Uses paired peak ratios, not the peak of instantaneous ratios."""
import sys,hashlib,json,csv
from pathlib import Path as P
import numpy as np
here=P(__file__).resolve().parent
sys.path.insert(0,str(here))
from compare_results import save,dump,series,sha,mises
def do(root,group):
    output=here.parent/('results'+group)
    viewer=here.parent/('viewer'+group)
    peaks=series(output/'peaks.csv')
    checks=[]
    for row in peaks:
        t=row['mm'];case=row['case']
        wd=root/(('A' if case=='E07' else group)+('120' if t=='120' else ''))/'post'
        h=np.load(wd/(case+'_hist.npz'));tt=h['t'];mask=tt>=(0 if case=='E07' else 30)
        vm=mises(h['s0'][:,None]+h['ds'])
        k=int(np.argmax(vm[:,mask].max(axis=1)))
        sampled=mask & ((np.abs(tt-np.round(tt))<.0001)|(tt==tt[-1]))
        assert sampled.sum()==250
        assert np.abs(vm[:,mask].max()-float(row['selected_MPa']))<1.e-6
        global_field=float(row['plate_MPa'])
        checks.append(dict(mm=t,case=case,all_IP_1s_MPa=global_field,selected48_1s_MPa=vm[:,sampled].max(),selected48_005s_MPa=vm[:,mask].max(),selected_site=row['selected_site'],selected_t_s=row['selected_t_s'],selected_increase_pct=100*(vm[:,mask].max()/vm[:,sampled].max()-1),relative_to_all_IP_coarse_pct=100*(vm[:,mask].max()/global_field-1)))
        if case.startswith('C'):
            i=h['ip_index'][k]
            vals=np.concatenate([np.tile(h['s0'][k],(len(tt),1)),h['ds'][k]],axis=1)
            np.savetxt(output/(t+'_'+case+'_IP'+str(i//8+1)+'_'+str(i%8+1)+'.csv'),np.column_stack((tt,vals,vm[k])),delimiter=',',fmt='%.10g',
                   comments='',header='t_s,'+','.join([prefix+code+'_MPa'for prefix in ['S0_','dS_']for code in ['11','22','33','12','13','23']])+',vm_MPa')
    save(output/'resolution.csv',checks)
    figures=[]
    for f in sorted(viewer.glob('plates_*.json')):
        for m in json.loads(f.read_bytes()):
            row=next(r for r in peaks if r['case']==m['case'] and r['mm']==m['file'][1:4])
            assert m['site']==row['plate_site'] and abs(m['max_IP_MPa']-float(row['plate_MPa']))<1.e-3
            assert abs(float(row['plate_t_s'])-m['t_s'])<1.e-5
            figures.append(dict(**m,sha256=sha(viewer/m['file'])))
    assert len({r['sha256'] for r in figures})==len(figures)==4
    dump(viewer/'verification.json',figures)
    for mm in ['100','120']:
        order=json.loads((root/(group+('120' if mm=='120' else ''))/'post/order.json').read_bytes())
        assert all(r['names']==['S11','S22','S33','S12','S13','S23'] for r in order.values())
        dump(output/(mm+'_S_order.json'),order)
if __name__=='__main__':do(P(sys.argv[1]),sys.argv[2])
