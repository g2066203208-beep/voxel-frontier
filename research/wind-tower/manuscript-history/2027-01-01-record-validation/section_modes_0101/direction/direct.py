"""Independent rotation of both input channels BEFORE pulse convolution.
Compare with two-basis reconstruction and separate angle vs. time shifts of the controlling peak.
Run after run.py. Paths are relative to the record-validation folder.
"""
from run import *
def examine(model,allout,parts,series,cardinals):
    data=rows(here/(model+'_bounds.csv'))
    cases=['W50_30_7R06','W50_30_6D04','W25_300_6R03']
    print(model,flush=True)
    cfg={r['scenario'][1]+r['record_id']:r for r in rows(src.base/'input_manifest63.csv')}
    h=[np.load(model+'_extract/'+ax+'_GU.npy',mmap_mode='r') for ax in ('PX','PZ')]
    # Read the two coefficients by mode from the previously published CSV.
    tab=rows(here.parent/(model+'_modes.csv'))
    mat=np.array([[float(q['M1']),float(q['M2'])] for q in tab])
    names=['ref90',*rules];indices=[np.flatnonzero(row)for row in sets(model)]
    for key,w,a,b in loops(model,set(cases),check=False):
        kk=cases.index(key)
        pick=next(r for r in data if r['key']==key and r['method']==('frequency' if kk<2 else 'section'))
        wind,shift,record=key.split('_');start=int(shift);g=src.loadrec(cfg[record])
        z='AW90' if model=='A90' else model
        Qw=np.load(z+'_extract/'+wind+'_GU.npy',mmap_mode='r')[:,start*200:start*200+g.shape[1]].astype(float)
        if model=='A90':Qw=np.load('AW_to_A.npy')@Qw
        for deg in ([37.,113.,257.][kk],float(pick['witness_deg'])):
            u=np.deg2rad(deg)
            # Post-rotation there is no PGA rescaling, time shift or trace exchange.
            x,z1=g
            g2=np.vstack((x*np.cos(u)-z1*np.sin(u),x*np.sin(u)+z1*np.cos(u)))
            gerr=float(np.max(abs(np.hypot(*g2)-np.hypot(*g))))
            assert gerr<1.e-12
            Qg=src.seismic(h,g2)
            q=Qg+Qw
            direct=np.array([mat[ix].T@q[ix] for ix in indices])
            y=w+a*np.cos(u)+b*np.sin(u)
            # Compare full traces; independently search both peak times.
            j0=np.argmax(np.linalg.norm(direct[0],axis=0))
            ref=np.linalg.norm(direct[0,:,j0])
            e=direct[0,:,j0]/ref
            for i,name in enumerate(names):
                t=int(np.argmax(np.linalg.norm(direct[i],axis=0)))
                r=float(np.linalg.norm(direct[i,:,t]))
                d=float(np.max(abs(direct[i]-y[i]))); pp=100.*(1.-r/ref)
                assert d<1.e-7 and t==np.argmax(np.linalg.norm(y[i],axis=0))
                if name==pick['method'] and deg==float(pick['witness_deg']):assert abs(pp-float(pick['witness_signed_pct']))<1.e-7
                allout.append(dict(model=model,key=key,deg=deg,rule=name,source_sha256=cfg[record]['input_sha256'],
                    input_norm_gap=gerr,max_component_gap_MNm=d,peak_MNm=r,peak_time_s=start+t*.005,signed_pct=pp))
                if i==0:continue
                lost=np.setdiff1d(np.arange(90),indices[i])
                wmode=(mat[lost]@e)*Qw[lost,j0];gmode=(mat[lost]@e)*Qg[lost,j0];tot=wmode+gmode
                w90=float(w[0,:,j0]@e);g90=float(direct[0,:,j0]@e)-w90
                turn=float(np.linalg.norm(direct[i,:,j0])-e@direct[i,:,j0]);timegap=float(r-np.linalg.norm(direct[i,:,j0]))
                assert abs(ref-r-(tot.sum()-turn-timegap))<1.e-9 and min(turn,timegap)>-1.e-10
                top=np.argsort(abs(tot))[::-1][:3]
                row=dict(model=model,key=key,deg=deg,method=name,M90_MNm=ref,M39_MNm=r,t90_s=start+j0*.005,t39_s=start+t*.005,
                    signed_pct=pp,wind90_proj=w90,quake90_proj=g90,wind_lost=wmode.sum(),quake_lost=gmode.sum(),omitted_proj=tot.sum(),
                    direction_gap=turn,time_gap=timegap,signed_diff=ref-r)
                for j,idm in enumerate(top,1):
                    row['mode'+str(j)]=lost[idm]+1;row['proj'+str(j)]=tot[idm]
                parts.append(row)
        for ang in (0.,90.,180.,270.,float(pick['witness_deg'])):
            v=circle.at(w,a,b,np.deg2rad(ang))
            for j,name in enumerate(rules):
                cardinals.append(dict(model=model,key=key,deg=ang,method=name,signed_pct=v[0][j],L2_pct=v[1][j],
                    ref_peak_MNm=v[3][0],selected_peak_MNm=v[3][j+1],ref_t_s=start+v[2][0]*.005,selected_t_s=start+v[2][j+1]*.005))
        if model!='A90':continue
        # Every quarter of a degree, unpruned all-time calculation for the three examples.
        degs=np.sort(np.append(np.arange(0,360.01,.25),float(pick['witness_deg'])))
        c=circle.coef(w,a,b)
        em=circle.coef(w[1:]-w[0],a[1:]-a[0],b[1:]-b[0]).sum(1)
        full=c[0].sum(0)
        for lo in range(0,len(degs),32):
            ang=degs[lo:lo+32]
            D=circle.basis(np.deg2rad(ang))
            peak=[];tt=[]
            for mat1 in c:
                y=D@mat1.T
                peak.append(np.sqrt(y.max(1)));tt.append(y.argmax(1))
            l2=100*np.sqrt((D@em.T)/(D@full)[:,None])
            for h1,d in enumerate(ang):
                r=dict(key=key,deg=d,ref90=peak[0][h1],t90=start+.005*tt[0][h1])
                for i,tag in enumerate(rules,1):
                    r[tag+'_P']=peak[i][h1];r[tag+'_t']=start+.005*tt[i][h1]
                    r[tag+'_signed_pct']=100*(1-peak[i][h1]/peak[0][h1]);r[tag+'_L2_pct']=l2[h1,i-1]
                series.append(r)
        for item in [x for x in data if x['key']==key]:
            for ext,tag in [('_signed_pct','peak_hi_pct'),('_L2_pct','L2_hi_pct')]:
                mx=max(abs(v[item['method']+ext]) for v in series if v['key']==key)
                assert mx<=float(item[tag])+1.e-8,(key,tag,mx,item[tag])
if __name__=='__main__':
    allout=[];parts=[];series=[];cardinals=[]
    for model in (sys.argv[1:] or models):
        examine(model,allout,parts,series,cardinals)
    prefix='pilot_' if len(allout)!=96 else ''
    for f,z in zip(('rotated.csv','projection.csv','angles.csv','examples.csv'),(allout,parts,series,cardinals)):
        if z:save(prefix+f,z)
    print(len(allout),len(parts),len(series),len(cardinals),max(x['max_component_gap_MNm']for x in allout))
