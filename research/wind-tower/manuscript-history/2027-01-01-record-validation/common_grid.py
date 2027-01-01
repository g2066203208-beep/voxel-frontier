"""Reconcile outer flange contrasts across discretizations of the top concrete segment.
Reference = original coarse geometry under each record at its own peak instant.
Same flange integration points across all models. Stresses in MPa. No FE solve.
The first two paths accept two and three pairs of meshes, respectively.
"""
from diameter90 import *
from turn90 import local
from response import history
import sys,math,statistics as st
def checksum(rows):
 return [(t['record'],int(t['Fo_element']),int(t['Fo_ip']),float(t['Fo_s']))for t in rows]
def f(x,k):return float(x[k])
def close(a,b,lim=2e-6):
 assert abs(a-b)<=lim,(a,b)
def sample(code,origin):
 d,g,z,S=fields(code)
 w,p,geo=plate(code,g)
 ids=np.flatnonzero(np.repeat(np.linalg.norm(geo.mean(1)[:,[0,2]],axis=1)>=2.35,8))
 assert len(ids)==20736
 pos=p[ids];wt=w[ids]/w[ids].sum();sl=sliceidx(z,'F')
 err,opp=cKDTree(pos).query(pos*np.array([-1,1,-1]))
 assert err.max()<1.e-6 and np.all(opp[opp]==np.arange(len(ids)))
 plane=np.round(np.degrees(np.arctan2(pos[:,2],pos[:,0]))%360,3)
 assert len(np.unique(plane))==432
 P0=g['PT_BALANCE'][sl][ids].astype(float)*1.e-6
 G=g['Gravity'][sl][ids].astype(float)*1.e-6
 PE=g['Gravity_PEEQ_F'].reshape(-1)[ids].astype(float)
 M=np.ascontiguousarray(S[:,sl][:,ids,:].reshape(90,-1))
 hist={r['record']:r for r in readcsv(code+'_mesh_check.csv')}
 assert len(hist)==len(origin)==21
 tab=[];points=[];qcols=[];val=[]
 for k,e0,ip0,t0 in origin:
  x=hist[k];step=int(round(t0/.005));gnd=record('8'+k);q=conv(d,gnd)
  if q.shape[1]<=step:raise RuntimeError(k)
  assert q.shape[0]==90
  qcols.append(q[:,step].copy())
  if k=='R02':
   direct=history(d,'ER02','GU')[:,step]
   val.append(direct)
 U=np.vstack(qcols+val).astype(float)
 D=(U@M).reshape(len(U),len(ids),6)*1.e-6
 rows=[];stress=[]
 for n,(k,e0,ip0,t0) in enumerate(origin):
  x=hist[k];h=D[n];V=vm(G+h)
  a=np.searchsorted(ids,8*(e0-1)+ip0-1);assert ids[a]==8*(e0-1)+ip0-1
  o=opp[a];r=V.argmax();s=np.searchsorted(ids,8*(int(x['Fo_element'])-1)+int(x['Fo_ip'])-1)
  assert ids[s]==8*(int(x['Fo_element'])-1)+int(x['Fo_ip'])-1
  if code=='A90':
   close(f(x,'Fo'),V[a]);assert a==r
  er=0.
  if k=='R02':
   er=abs(vm(G+D[-1])-V).max();assert er<0.00002,er
  z0=f(x,'Fo');end=f(x,'Fo_s')
  assert z0>=V[r]-1.e-6
  row=dict(model=code,record=k,t_s=t0,t_peak=end,element=e0,ip=ip0,angle=plane[a],opposite_angle=plane[o],
   first=V[a],opposite=V[o],gap=V[a]-V[o],peak= z0,peak_at_t=V[r],peak_angle=plane[s],
   peak_element=int(x['Fo_element']),peak_ip=int(x['Fo_ip']),at_t_angle=plane[r],ref_vm_PT=vm(P0[a]),ref_vm_G=vm(G[a]),ref_vm_D=vm(h[a]),
   ref_PE=PE[a],opposite_PE=PE[o],mean_at_t=V@wt,peak_move=int(r!=a),
   location=V[r]-V[a],time=z0-V[r],fixed_mean_ratio=V[a]/(V@wt),
   R02_direct_max_error=er if k=='R02'else '')
  rows.append(row)
  for lab,i in (('reference',a),('opposite',o)):
   j=ids[i]
   rnorm=np.linalg.norm(pos[i,[0,2]]);u,v=pos[i,[0,2]]/rnorm
   basis=np.array([[u,0,v],[0,1,0],[-v,0,u]])
   r0=dict(model=code,record=k,point=lab,element=j//8+1,ip=j%8+1,t_s=t0,angle=plane[i],y=pos[i,1],radius=rnorm,stress_eq=V[i],peq=PE[i])
   for name,A in [('tension',P0[i]),('gravity',G[i]-P0[i]),('earthquake',h[i])]:
    for comp,y in zip(['rr','yy','tt','ry','rt','yt'],local(A,basis)):r0[name+'_'+comp]=y
   stress.append(r0)
 return rows,stress
def compare(S,k0,m0):
 a,b=[np.stack([np.array([r[p+'_'+c]for c in ('rr','yy','tt','ry','rt','yt')])for p in ('tension','gravity','earthquake')])for r in (S[k0],S[m0])]
 for key1 in ('element','ip','t_s','angle','radius','y'):assert S[k0][key1]==S[m0][key1],key1
 x=a.sum(0);y=b.sum(0)
 close(S[k0]['stress_eq'],vm(x));close(S[m0]['stress_eq'],vm(y))
 terms=np.r_[1.,1.,1.,2.,2.,2.];q=x+y;q[:3]-=q[:3].mean()
 delta=1.5*(b-a)*q*terms/(vm(x)+vm(y));v=delta.sum(1)
 close(float(v.sum()),vm(y)-vm(x));return v,delta
def main(q):
 scenarios=[('AB90','A90','B90'),('R90','RA9','RB9'),('I90','IA9','IB9')][:q]
 codes=[xx for group in scenarios for xx in group[1:]]
 origin=checksum(readcsv('A90_mesh_check.csv'))
 snapshots=[];tensors=[]
 for c in codes:
  r,s=sample(c,origin);snapshots.extend(r);tensors.extend(s)
  print('read',c,len(r),flush=True)
 ss={(u['model'],u['record']):u for u in snapshots}
 vv={(u['model'],u['record'],u['point']):u for u in tensors}
 assert len(ss)==len(snapshots) and len(vv)==len(tensors)
 lines=[];terms=[]
 for x,y,kind in [(j[1],j[2],'wall')for j in scenarios]+[(s,t,'grid')for s in ('A90','B90') for t in codes[2:]if t[1]==s[0]]:
  for k,*_ in origin:
   a=ss[x,k];b=ss[y,k]
   key=dict(kind=kind,base=x,after=y,record=k,t_s=a['t_s'])
   h=[]
   for pt in ('reference','opposite'):
    d,m=compare(vv,(x,k,pt),(y,k,pt));h.append(d)
    for name1,u in zip(('tension','gravity','earthquake'),m):
     terms.append(dict(**key,point=pt,phase=name1,total=sum(u),**dict(zip(('rr','yy','tt','ry','rt','yt'),u))))
   d=h[0];eg=d-h[1]
   rec=dict(**key,**{v:b[v]-a[v]for v in ('peak','first','opposite','gap','location','time','mean_at_t')},
    fixed_PT=d[0],fixed_G=d[1],fixed_dyn=d[2],gap_PT=eg[0],gap_G=eg[1],gap_dyn=eg[2])
   close(rec['first'],sum(d));close(rec['gap'],sum(eg));close(rec['peak'],sum(d)+rec['location']+rec['time'])
   lines.append(rec)
 table={(r['base'],r['after'],r['record']):r for r in lines}
 additional=[]
 for name,x,y in scenarios[1:]:
  for k,*_ in origin:
   A=table['A90','B90',k];C=table[x,y,k];U=table['A90',x,k];V=table['B90',y,k]
   measures=('peak','first','opposite','gap','fixed_PT','fixed_G','fixed_dyn','gap_PT','gap_G','gap_dyn','location','time','mean_at_t')
   diff={u:C[u]-A[u]for u in measures}
   # Individual prestress, gravity and dynamic projections use different
   # secant directions when changing the wall first versus changing the grid
   # first. Only their sums and the scalar responses are path independent.
   for u in ('peak','first','opposite','gap','location','time','mean_at_t'):close(diff[u],V[u]-U[u])
   for h in ('fixed','gap'):
    trio=[h+'_'+v for v in ('PT','G','dyn')]
    for u in trio:diff[u+'_grid_projection']=V[u]-U[u]
    close(sum(diff[u] for u in trio),sum(diff[u+'_grid_projection']for u in trio))
   close(diff['gap'],diff['gap_PT']+diff['gap_G']+diff['gap_dyn'])
   close(diff['peak'],diff['first']+diff['location']+diff['time'])
   additional.append(dict(grid=name,record=k,base_wall=A['peak'],fine_wall=C['peak'],opposing=int(A['peak']*C['peak']<0),
     original_gap=ss['A90',k]['gap'],new_gap=ss[x,k]['gap'],initial_change=U['gap_PT'],gravity_change=U['gap_G'],seismic_change=U['gap_dyn'],**diff))
   if k in ('D07','R04','R03'):
    print(name,k,'base grid gap terms',*[round(a,4)for a in (U['gap_PT'],U['gap_G'],U['gap_dyn'])],
        'effect difference',*[round(diff[c],4)for c in ('peak','first','location','time')])
 for group in scenarios:
  T=[r for r in lines if r['base']==group[1]and r['kind']=='wall']
  print(group[0],len(T),'outer volume mean down',sum(u['mean_at_t']<0 for u in T),'median',round(st.median(u['mean_at_t']for u in T),5))
 pref='common_grid'if q==3 else 'cg'+str(q)
 for path,t in [('states',snapshots),('tensors',tensors),('components',terms),('pairs',lines),('contrast',additional)]:csvout(pref+'_'+path+'.csv',t)
 print('consistent',len(snapshots),len(tensors),len(lines),len(additional))
if __name__=='__main__':main(int(sys.argv[1])if len(sys.argv)>1 else 3)