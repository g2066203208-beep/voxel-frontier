"""Component-wise thickness decomposition of existing exported ODB stresses.
Input: CSV from extract_existing_flange_total_20261217.py, with the 12 plan elements.
No solver, no ODB write, no stress history generated. Tests use separately labelled synthetic data.
"""
from __future__ import annotations
import argparse,csv,hashlib,itertools,json,math
from pathlib import Path
import numpy as np
GLOBAL=('S11','S22','S33','S12','S13','S23')
LOCAL=('rr','tt','yy','rt','ry','ty')

def tensor(s):
    s=np.asarray(s,float)
    if s.shape[-1]!=6 or not np.isfinite(s).all():raise ValueError('Six finite stress components required')
    t=np.zeros(s.shape[:-1]+(3,3));t[...,0,0]=s[...,0];t[...,1,1]=s[...,1];t[...,2,2]=s[...,2]
    t[...,0,1]=t[...,1,0]=s[...,3];t[...,0,2]=t[...,2,0]=s[...,4];t[...,1,2]=t[...,2,1]=s[...,5]
    return t

def components(t):
    t=np.asarray(t,float)
    return np.stack([t[...,0,0],t[...,1,1],t[...,2,2],t[...,0,1],t[...,0,2],t[...,1,2]],axis=-1)

def mises(s):
    s=np.asarray(s,float)
    return np.sqrt(.5*((s[...,0]-s[...,1])**2+(s[...,1]-s[...,2])**2+(s[...,2]-s[...,0])**2)+3*np.sum(s[...,3:]**2,axis=-1))

def decompose(stress_global,y,weights,y_bottom,y_top,basis):
    """3D flat-thickness tensor projection, with exact Gauss quadrature weights.
    Local order r,t,+Y is right handed. Bending interpretation is for in-plane rr,tt,rt.
    Thickness normal/shears are retained but not promoted to pressure-vessel stress categories.
    """
    y=np.asarray(y,float);w=np.asarray(weights,float);q=np.asarray(basis,float);s=np.asarray(stress_global,float)
    if s.shape!=(6,6) or y.shape!=(6,) or w.shape!=(6,):raise ValueError('Six actual sampling points per line are required')
    if not(np.isfinite(y).all() and np.isfinite(w).all() and (w>0).all()):raise ValueError('Invalid quadrature geometry')
    if not np.all(np.diff(y)>0):raise ValueError('Thickness positions must be strictly increasing')
    t=y_top-y_bottom
    if t<=0 or abs(sum(w)-t)>1e-10:raise ValueError('Weights do not span actual thickness')
    if not np.allclose(q@q.T,np.eye(3),atol=1e-12,rtol=0) or np.linalg.det(q)<0:raise ValueError('Basis must be proper orthonormal')
    z=y-(y_top+y_bottom)/2
    local=components(np.einsum('ij,njk,lk->nil',q,tensor(s),q))
    membrane=np.einsum('n,nk->k',w,local)/t
    moment=np.einsum('n,n,nk->k',w,z,local)
    bending=6*moment/t**2
    projected=membrane[None]+2*z[:,None]/t*bending[None]
    residual=local-projected
    force_error=np.einsum('n,nk->k',w,residual)
    moment_error=np.einsum('n,n,nk->k',w,z,residual)
    scale=max(float(np.max(np.abs(local))),1.)
    if np.max(np.abs(force_error))>1e-10*scale*t or np.max(np.abs(moment_error))>1e-10*scale*t*t:
        raise ValueError('Membrane/bending decomposition does not reproduce integrated force and moment')
    return {'membrane':membrane,'bending_top':bending,'sampled_residual_abs_peak':np.max(np.abs(residual),axis=0),
       'force_per_width':membrane*t,'moment_per_width':moment,'local_samples':local,
       'membrane_mises':float(mises(membrane)),'linear_top_mises':float(mises(membrane+bending)),
       'linear_bottom_mises':float(mises(membrane-bending)),
       'force_residual':float(np.max(np.abs(force_error))),'moment_residual':float(np.max(np.abs(moment_error)))}

def load_plan(path):
    p=json.loads(path.read_text());assert p['schema']==1 and p['path_count']==16 and p['element_count']==12
    return p

def frame_rows(rows):
    seen=set()
    for (step,frame),group in itertools.groupby(rows,key=lambda r:(r['step'],int(r['frame_index']))):
        if (step,frame) in seen:raise ValueError('Repeated or unsorted frame group')
        seen.add((step,frame));group=list(group)
        times={float(r['step_time_s']) for r in group}
        if len(times)!=1:raise ValueError('Frame time mismatch')
        values={}
        for r in group:
            key=(int(r['element']),int(r['integration_point']),int(r['section_point']))
            if key in values:raise ValueError('Duplicate material point '+str(key))
            if r['stress_basis']!='global':raise ValueError('Explicit global components required before cylindrical transformation')
            v=np.array([float(r['total_'+c+'_MPa']) for c in GLOBAL])
            if not np.isfinite(v).all():raise ValueError('Nonfinite actual stress values')
            if 'total_mises_MPa' in r:
                if not math.isclose(float(mises(v)),float(r['total_mises_MPa']),rel_tol=1e-9,abs_tol=1e-8):raise ValueError('Component/invariant inconsistency')
            values[key]=v
        yield step,frame,next(iter(times)),values

def process(planfile:Path,history:Path,out:Path):
    plan=load_plan(planfile)
    if out.exists():raise FileExistsError('Output exists')
    out.mkdir(parents=True)
    required={ (p['element'],p['integration_point'],p['section_point']) for line in plan['paths'] for p in line['points'] }
    expected_sha=hashlib.sha256(history.read_bytes()).hexdigest()
    stat={};count=0
    headers=['step','frame_index','time_s','path','anchor_element','thickness_m']
    for typ in ('membrane','bending_top','sampled_residual_abs_peak'):
        headers += [typ+'_'+c+'_MPa' for c in LOCAL]
    headers += ['N_rr_MN_per_m','N_tt_MN_per_m','N_rt_MN_per_m','M_rr_MNm_per_m','M_tt_MNm_per_m','M_rt_MNm_per_m','membrane_mises_MPa','linear_top_mises_MPa','linear_bottom_mises_MPa','force_residual_MN_per_m','moment_residual_MNm_per_m']
    with history.open(newline='',encoding='utf-8-sig') as source,(out/'section_components.csv').open('w',newline='') as target:
        reader=csv.DictReader(source);writer=csv.writer(target);writer.writerow(headers)
        for step,frame,time,values in frame_rows(reader):
            if not required<=set(values):raise ValueError('Missing original section samples: '+str(sorted(required-set(values))[:8]))
            count+=1
            for line in plan['paths']:
                points=line['points'];y=np.array([p['position_m'][1] for p in points]);weights=np.array([p['weight_m'] for p in points])
                stress=np.stack([values[p['element'],p['integration_point'],p['section_point']] for p in points])
                r=decompose(stress,y,weights,line['y_bottom_m'],line['y_top_m'],line['basis_rows_r_t_y'])
                row=[step,frame,time,line['id'],line['anchor_element'],line['thickness_m']]
                for typ in ('membrane','bending_top','sampled_residual_abs_peak'):row.extend(r[typ])
                row.extend(r['force_per_width'][[0,1,3]]);row.extend(r['moment_per_width'][[0,1,3]])
                row += [r['membrane_mises'],r['linear_top_mises'],r['linear_bottom_mises'],r['force_residual'],r['moment_residual']]
                writer.writerow(row)
                key=step+'::'+line['id'];peak=max(r['linear_top_mises'],r['linear_bottom_mises'])
                if key not in stat or peak>stat[key]['linear_endpoint_mises_MPa']:
                    stat[key]={'step':step,'path':line['id'],'frame_index':frame,'time_s':time,'linear_endpoint_mises_MPa':peak,'membrane_MPa':r['membrane'].tolist(),'bending_top_MPa':r['bending_top'].tolist()}
    if count==0:raise ValueError('No actual frame rows')
    receipt={'source_history_sha256':expected_sha,'section_plan_sha256':hashlib.sha256(planfile.read_bytes()).hexdigest(),'frames':count,'paths':16,
        'step_path_linear_endpoints':list(stat.values()),'solver_invoked':False,'scope':'Existing reference-thickness component decomposition, not new FE response or code stress classification.'}
    (out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print('EXISTING_SECTION_POSTPROCESS',count,'frames',16,'paths')
    return receipt

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--plan',type=Path,required=True);p.add_argument('--history',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();process(a.plan,a.history,a.out)
