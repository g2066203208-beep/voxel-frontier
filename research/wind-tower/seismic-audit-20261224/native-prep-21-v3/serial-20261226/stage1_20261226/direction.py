"""Rotate ground acceleration inputs as a pair. Relative to the reference record axes; no rescaling."""
from paired_inputs import *
deg=np.arange(0,360,15)
def trig(angle):
 a=np.deg2rad(angle);return np.cos(a),np.sin(a)
def vm2(x):
 a,b,c,d,e,f=np.moveaxis(x,-1,0)
 return .5*((a-b)**2+(b-c)**2+(a-c)**2)+3*(d*d+e*e+f*f)
def eig(x):
 q=x[...,[0,3,4,3,1,5,4,5,2]].reshape(x.shape[:-1]+(3,3))
 return np.linalg.eigvalsh(q)
def envelope(df,groups,items,outfile):
 out=[]
 for k,g in df.groupby(groups):
  if type(k)!=tuple:k=(k,)
  a=dict(zip(groups,k))
  for x in items:
   v=g[x].abs();i=v.idxmax()
   a.update({x+'_maxabs':v.max(),x+'_minabs':v.min(),x+'_deg':int(g.loc[i,'deg']),x+'_t_s':g.loc[i,x+'_t_s'],x+'_0':g.loc[g.deg==0,x].iloc[0]})
  out.append(a)
 save(out,outfile)
def global_angles():
 assert len(pd.read_csv('check_rna.csv'))==14 and pd.read_csv('check_rna.csv')[['L2_relative','Linf_normalized']].max().max()<.001
 wv={w.name:read(w) for w in wind}
 meta=pd.read_csv('pairs22.csv').set_index('case')
 pq=pd.read_csv('polarity.csv');ref=pq[pq.onset_s==30].set_index(['eq','wind','angle_deg'])
 eq=[];combo=[];checks=[]
 for d in E:
  rid=d.name[10:13];q=np.load('check_'+rid+'.npz')
  zero=q['original'];ort=q['calc90']
  assert np.max(abs(zero-read(d)))==0
  for angle in deg:
   c,s=trig(angle);a=c*zero+s*ort
   u,tu,acc,ta=peak4(a)
   eq.append(dict(eq=rid,deg=angle,U=u,U_t_s=tu,A=acc,A_t_s=ta))
   for w,vals in wv.items():
    win=vals[:,6000:6000+a.shape[1]]
    uu,tt,aa,at=peak4(win+a)
    phi=(meta.loc[d.name,'energy_axis_deg']+angle-meta.loc[w,'mean_force_axis_deg'])%180
    combo.append(dict(eq=rid,wind=w,deg=angle,energy_force_angle_deg=min(phi,180-phi),U=uu,U_t_s=tt,A=aa,A_t_s=at))
    if angle in [0,180]:
     p=ref.loc[(rid,w,angle)];checks.append(max(abs(p.U_m-uu),abs(p.A_mps2-aa)))
 assert max(checks)<1.e-7 and len(checks)==210 and len(combo)==2520
 print('direct agreement (210)',max(checks),flush=True)
 save(eq,'angles_rna7.csv'); save(combo,'angles_wind_eq.csv')
 df=pd.DataFrame(combo);df['wind_mps']=df.wind.str[1:3]
 envelope(df,['eq','wind'],['U','A'],'wind_eq_envelopes.csv')
 for _,m in df.groupby('wind_mps'):
  save(m.to_dict('records'),'angles_'+_+'.csv')
 print('global angles complete',flush=True)
def local_angles():
 df=pd.read_csv('check_stress.csv')
 assert len(df)==28 and df[['L2_relative','Linf_normalized']].max().max()<.001
 m=pd.read_csv('monitors.csv')
 inner=(m.region=='FLANGE_SOLID')&(m.r_m<2.35);outer=(m.region=='FLANGE_SOLID')&~inner
 masks=[np.flatnonzero(i) for i in (inner,outer,m.region=='SSEG_01',m.region=='CSEG_31')]
 eq=[];ex=[]
 for d in E:
  rid=d.name[10:13];z=np.load('stress_'+rid+'.npz')
  base=z['base'][:,None,:];zero=z['zero'];ort=z['ninety'];t=z['ts']
  for angle in deg:
   c,s=trig(angle);row={'eq':rid,'deg':angle}
   for k,ids in enumerate(masks):
    y=base[ids]+c*zero[ids]+s*ort[ids]
    if k<3:arr=[(['inner','outer','S01'][k],np.sqrt(vm2(y)))]
    else:
     principal=eig(y);arr=[('C31S1',principal[:,:,2]),('C31S3',principal[:,:,0])]
    for label,b in arr:
     ii,jj=np.unravel_index((np.argmin(b) if label=='C31S3' else np.argmax(b)),b.shape)
     row.update({label:b[ii,jj],label+'_t_s':t[jj],label+'_index':int(ids[ii])})
   eq.append(row)
  print('local',rid,flush=True)
 save(eq,'angles_local7.csv')
 envelope(pd.DataFrame(eq),['eq'],['inner','outer','S01','C31S1','C31S3'],'local_envelopes.csv')
def combined_plate():
 # Hold R05 fixed, sample only the common 48 IP. Compare independent extrema of Mises after tensor addition.
 r='R05';z=np.load('stress_R05.npz');sel=z['plate'];ts=z['ts']
 # Main history grid ends with a non-grid sample. Use synchronous points only; do not interpolate.
 idx=np.rint(ts/.05).astype(int);ok=np.abs(ts-idx*.05)<2.e-5
 base=z['base'][sel,None,:];q=np.load(E[4]/'verified/extra.npz')
 a=q['history_raw_Pa'][:,ok,:]/1e6;b=z['ninety'][sel][:,ok,:]
 grid=idx[ok];xx=pd.read_csv('monitors.csv').iloc[sel]
 assert len(grid)==3000 and np.all(grid==np.arange(3000))
 out=[];check=[]
 for d in wind:
  v=np.load(d/'verified/extra.npz')
  assert np.array_equal(q['history_region'],v['history_region']) and np.array_equal(q['components'],v['components'])
  assert np.max(abs(v['stress_time_s'][grid+600]-30-ts[ok]))<2e-5
  w=v['history_raw_Pa'][:,grid+600,:]/1.e6
  for angle in deg:
   c,s=trig(angle);increment=c*a+s*b
   vm=np.sqrt(vm2(base+w+increment))
   row=dict(eq=r,wind=d.name,deg=angle)
   for name,mask in [('inner',xx.r_m<2.35),('outer',xx.r_m>=2.35)]:
    ids=np.flatnonzero(mask)
    i,j=np.unravel_index(vm[ids].argmax(),vm[ids].shape);p=ids[i]
    row.update({name:vm[p,j],name+'_t_s':grid[j]*.05,name+'_index':sel[p]})
   out.append(row)
 save(out,'plate48_wind_R05.csv')
 envelope(pd.DataFrame(out),['eq','wind'],['inner','outer'],'plate48_envelopes.csv')
 print('shared 48 IP',len(out),flush=True)
if __name__=='__main__':
 assert __debug__
 global_angles();local_angles();combined_plate()