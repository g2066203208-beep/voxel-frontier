"""Dimensionless paired comparisons. All grids are descriptive. No probability model."""
import sys
sys.dont_write_bytecode=True
from common import *
eq_src=rows(b/'package/input_manifest63.csv')
inputs={r['case_id']:r for r in eq_src}
meta=table(X/'records63.csv').rename(columns={'case':'case_id'})
meta['record']=meta.case_id.str[-3:]
meta['scenario']=meta.case_id.str[-7:-4];meta['suite']=meta.record.str[0]
assert len(inputs)==len(meta)==meta.case_id.nunique()==63
assert meta.event.nunique()==14 and meta.record.nunique()==21
assert (meta.status=='HOLD_RESEARCH_CANDIDATE').all()and(meta.groupby('scenario').event.nunique()==7).all()
assert meta.groupby('record').event.nunique().eq(1).all()
event=dict(zip(meta.record,meta.event));station=dict(zip(meta.record,meta.station))
def wave(cid):
 r=inputs[cid];f=src(b/'package'/r['input_file'],r['input_sha256'])
 lines=f.read_text(encoding='ascii').strip().split('*Amplitude, name=PE_')
 n=int(r['npts']);t=np.arange(n)*.005
 assert len(lines)==3 and r['status']=='HOLD_RESEARCH_CANDIDATE'
 v=np.zeros((n,2))
 for i,item in enumerate(lines[1:]):
  header,body=item.split('\n',1);assert header.strip()=='XZ'[i]+', time=STEP TIME'
  u=np.fromstring(body.strip().replace('\n',','),sep=',').reshape(n,2)
  near(u[:,0],t,1.e-8);v[:,i]=u[:,1]
 assert np.isfinite(v).all()and not v[0].any()
 return v
def two(y):
 mu=y.mean();r=y.mean(1,keepdims=True)-mu;c=y.mean(0,keepdims=True)-mu;d=y-r-c-mu
 v=np.mean((y-mu)**2);a,b,i=[np.mean(p*p)for p in (r,c,d)]
 assert v>0 and abs(mu)>1.e-12
 near(a+b+i,v,max(1.e-12,1.e-9*v));near(y,mu+r+c+d,1.e-9)
 return dict(first_pct=100*a/v,second_pct=100*b/v,interaction_pct=100*i/v,
   first_total_rel_pct=relative_amplitude(y,0),second_total_rel_pct=relative_amplitude(y,1),
   interaction_rel_pct=100*math.sqrt(i)/abs(mu),mean=mu,CV_pct=100*math.sqrt(v)/abs(mu))
def earthquake(out):
 ev=table(S/'levels_events.csv');assert len(ev)==441
 groups=[];layers=[];aud=[]
 idx=meta.drop_duplicates('record').sort_values('record')
 for e,x in idx.groupby('event'):
  groups.append(dict(event=e,unique_records=len(x),record_station=' | '.join(x.record+' '+x.network+'.'+x.station),labels=len(x)*3))
 for r in idx.record:
  sub=meta[meta.record==r].sort_values('scenario');height=sub.target_original_axis_mps2.to_numpy()
  assert len({inputs[i]['source_record']for i in sub.case_id})==1
  g=wave(sub.iloc[-1].case_id)
  for cid,pg in zip(sub.case_id,height):
   w=wave(cid)
   near(w,g*(pg/height[-1]),1.e-10)
   assert inputs[cid]['input_sha256']==sub[sub.case_id==cid].verified_inc_sha256.iloc[0]
   aud.append(dict(case_id=cid,source_record=r,event=event[r],station=station[r],axis_target_mps2=pg,
      ratio_to_highest=pg/height[-1],max_abs_input_residual_mps2=np.max(abs(w-g*pg/height[-1])),npts=len(w)))
  for k,a in ev[ev.record==r].groupby('metric'):
   a=a.sort_values('case_id')
   assert list(a.case_id)==list(sub.case_id)
   y=abs(a.peak.to_numpy());amp=abs(a.initial_envelope.iloc[0])
   assert (y>0.).all()and a.initial_envelope.nunique()==1
   if k in ('U_m','A_abs_mps2'):near(y/y[-1],height/height[-1],1.e-8)
   for i,j in ((0,1),(1,2),(0,2)):
    ratio=height[j]/height[i];resp=y[j]/y[i]
    layers.append(dict(suite=r[0],record=r,event=event[r],metric=k,contrast=['6to7','7to8','6to8'][[(0,1),(1,2),(0,2)].index((i,j))],
      pga1=height[i],pga2=height[j],Y1=y[i],Y2=y[j],gravity_abs=amp,peak_t1=a.t_s.iloc[i],peak_t2=a.t_s.iloc[j],
      same_peak_time=int(abs(a.t_s.iloc[i]-a.t_s.iloc[j])<1.e-6),
      same_peak_site=int(str(a['index'].iloc[i])==str(a['index'].iloc[j])),
      ratio_input=ratio,ratio_output=resp,log_slope=math.log(resp)/math.log(ratio),
      normalized_ratio=resp/ratio,change_pct=100*(resp-1)))
 lin=pd.DataFrame(layers)
 assert len(lin)==441
 out.update(events=groups,inputs=aud,elasticity=lin)
 out['elasticity_summary']=lin.groupby(['suite','metric','contrast']).agg(records=('record','size'),e_min=('log_slope','min'),e_median=('log_slope','median'),e_max=('log_slope','max'),
    median_ratio=('normalized_ratio','median'),max_time_changes=('same_peak_time',lambda x:sum(1-x)),
    max_site_changes=('same_peak_site',lambda x:sum(1-x))).reset_index()
 ang=table(S/'angles_rna7.csv').merge(table(S/'angles_local7.csv'),on=['eq','deg'],validate='1:1')
 assert len(ang)==168 and ang.deg.nunique()==24
 recs=[]
 for r,x in ang.groupby('eq'):
  assert sorted(x.deg)==list(range(0,360,15))
  for k in ('U','A','inner','outer','S01','C31S1','C31S3'):
   y=abs(x.sort_values('deg')[k].to_numpy()).reshape(2,12).T
   y0=y[0,0];mu=y.mean();peak=y.max();dif=y[:,0]-y[:,1]
   near(dif,0.,1.e-7) if k in ('U','A') else None
   vals=two(y)
   recs.append(dict(record=r,event=event[r],metric=k,zero=y0,best=peak,
     maximizing_angle_first_deg=(y.T.ravel().argmax()*15),zero_miss_pct=100*(1-y0/peak),max_to_zero_gain_pct=100*(peak/y0-1),
     antipodal_gap_max_pct=100*np.max(abs(dif)/np.max(y,axis=1)),axis_main_pct=vals['first_pct'],
     polarity_main_pct=vals['second_pct'],interaction_pct=vals['interaction_pct'],
     axis_rel_pct=vals['first_total_rel_pct'],polarity_rel_pct=vals['second_total_rel_pct'],CV24_pct=100*y.std()/mu))
 direction=pd.DataFrame(recs)
 out['angles_by_record']=direction
 out['angle_summary']=direction.groupby('metric').agg(records=('record','size'),median_zero_miss_pct=('zero_miss_pct','median'),
     max_zero_miss_pct=('zero_miss_pct','max'),median_axis_rel_pct=('axis_rel_pct','median'),
     median_sign_rel_pct=('polarity_rel_pct','median'),median_interaction_pct=('interaction_pct','median'),
     max_sign_gap_pct=('antipodal_gap_max_pct','max')).reset_index()
def operating(out):
 f=table(H/'all21_reconstructed.csv');x=table(p/'paired_prefix.csv')
 z=table(p/'common_105.csv')
 for name,a in [('full',f),('prefix',x)]:
  assert len(a)==105 and not a.duplicated(['wind','record','metric']).any()
  c=a.merge(z,on=['wind','record','metric'],suffixes=('','_checked'),validate='1:1')
  near(c.WE,c.WE_checked if name=='full'else c.WE_prefix,1.e-5)
  near(c.t_WE_s+30.,c.t_global_s,1.e-6)
  a['window']=name
 both=pd.concat([f,x],ignore_index=True)
 frame=table(S/'monitors.csv')
 site={str(q.element)+'/IP'+str(q.ip):q.index for q in frame[frame.wind_shared==True].itertuples()}
 assert len(site)==48
 histories=[]
 for name in ('rna','stress'):
  histories.append(tuple(np.load(src(S/(name+'_'+ax+'.npy')),mmap_mode='r')for ax in 'XZ'))
 with np.load(src(S/'stress_R05.npz'))as source:base=source['base']
 assert base.shape==(119,6)
 targets=sorted([i for i in both.site.unique()if i!='RNA'])
 assert all(i in site for i in targets)
 wind={}
 for code in ('W09','C11','E07','W19'):
  dr=top/'FE21'/('R' if code=='C11'else'A')/'post'
  with np.load(src(dr/(code+'_reference.npz')))as fa:
   motion=fa['rel']
   near(fa['t'],np.arange(len(motion))*.005,2.e-5)
  with np.load(src(dr/(code+'_hist.npz')))as fa:
   iids=list(fa['ip_index'])
   ix=[iids.index((int(s.split('/')[0])-1)*8+int(s.split('IP')[-1])-1)for s in targets]
   near(fa['s0'][ix],base[[site[s]for s in targets]],1.e-8)
   ss=fa['ds'][ix].astype(float)
   near(fa['t'][:-1],np.arange(ss.shape[1]-1)*.05,2.e-5)
  wind[code]=(motion[6000:],ss[:,600:])if code!='E07'else(motion,ss)
 wind['W11']=tuple(u-v for u,v in zip(wind['C11'],wind['E07']))
 results=[]
 for record,part in both.groupby('record'):
  g=wave('NEW21_I7D_'+record)
  for r in part.itertuples():
   j=round(r.t_WE_s/.005);is_stress=r.site!='RNA';u,v=wind[r.wind]
   assert j<len(g)
   if is_stress:
    assert j%10==0
    a=v[targets.index(r.site),j//10]
    index=site[r.site];g0=base[index]
    h=[kernel[index]for kernel in histories[1]]
   else:
    which=slice(0,2)if r.metric=='U_m'else slice(2,4)
    a=u[j,which];g0=np.zeros(2);h=[kernel[which] for kernel in histories[0]]
   # Independent direct dot product for the exact response at the retained peak point.
   # Lag zero is pulse sample 1, per archived triangular impulse definition, not an FFT replay.
   e=sum(np.asarray(k[:,1:j+2],float)@g[j::-1,c]for c,k in enumerate(h))
   if r.metric=='A_abs_mps2':e+=g[j]
   if not is_stress:
    near(a,[r.W_X,r.W_Z],1.e-6);near(e,[r.E_X,r.E_Z],1.e-6)
   func=vm if is_stress else norm
   aa,ee,cc=[float(func(g0+q))for q in (a,e,a+e)]
   near([aa,ee,cc],[r.W_at_WE,r.E_at_WE,r.WE],1.e-5)
   cross=2*inner_product(a,e);base0=float(func(g0))
   stats=split_peak(r.W,r.E,cc,aa,ee,base0,cross)
   row=dict(window=r.window,wind=r.wind,speed_mps=r.speed_mps,record=record,event=event[record],metric=r.metric,
    dt_s=r.dt_s,n_time=r.n_time,t_last_sample_s=r.t_last_sample_s,W=r.W,E=r.E,WE=r.WE,gain_pct=r.gain_pct,
    W_t_s=r.t_W_s,E_t_s=r.t_E_s,WE_t_s=r.t_WE_s,WE_global_s=r.t_global_s,W_site=r.W_site,E_site=r.E_site,
    site=r.site,W_at_WE=aa,E_at_WE=ee,gravity_at_WE=base0,twice_product=cross,abs_peak_check=abs(cc-r.WE),**stats)
   for src_,v_ in [('W',a),('E',e),('G',g0)]:
    row.update({src_+'_'+comp:value for comp,value in zip(('S11','S22','S33','S12','S13','S23')if is_stress else('X','Z'),v_)})
   results.append(row)
 op=pd.DataFrame(results)
 out['operating']=op
 stats=[]
 for (win,key),sub in op.groupby(['window','metric']):
  for rem in ['none']+list(sorted(sub.record.unique()))+list(sorted(sub.wind.unique())):
   part=sub[(sub.wind!=rem)&(sub.record!=rem)]
   h=part.pivot(index='wind',columns='record',values='WE').to_numpy();assert np.isfinite(h).all()
   stats.append(dict(window=win,metric=key,drop=rem,**summary(part.gain_pct),**two(h),cross_positive=int((part.cross_sq_pct>1.e-10).sum()),
      **{'mean_'+col:part[col].mean()for col in ('smaller_sq_pct','base_sq_pct','lost_coincidence_sq_pct','cross_sq_pct','excess_sq_pct')}))
 out['operating_effects']=stats
def parked(out):
 z=table(D/'aligned/aligned.csv')
 assert len(z)==13230 and len(z.metric.unique())==21 and z.prior_metric.sum()==10710
 assert z.prior_abs_error.max()<1.e-6 and z.identity_residual.abs().max()<1.e-9
 assert not z.duplicated(['wind','record','deg','onset_s','metric']).any()
 chk=table(S/'polarity.csv').rename(columns={'eq':'record','angle_deg':'deg'})
 for k,x,y,u in [('U160','U_w_m','U_eq_m','U_m'),('A160','A_w_mps2','A_eq_mps2','A_mps2')]:
  sub=z[z.metric==k].merge(chk,on=['wind','record','deg','onset_s'],validate='1:1')
  assert len(sub)==630
  near(sub.W,sub[x]);near(sub.E,sub[y]);near(sub.WE,sub[u])
  near(sub.end_s,sub.window_s)
 stat=[];grp=[];rules=[];deletes=[]
 for (sp,metric),a in z.groupby(['speed','metric']):
  for (wind,r),x in a.groupby(['wind','record']):
   y=x.pivot(index='deg',columns='onset_s',values='WE').to_numpy()
   assert y.shape==(2,3) and np.isfinite(y).all()
   vals=two(y)
   grp.append(dict(speed=sp,wind=wind,record=r,event=event[r],metric=metric,
     polarity_total_rel_pct=vals['first_total_rel_pct'],onset_total_rel_pct=vals['second_total_rel_pct'],
     interaction_rel_pct=vals['interaction_rel_pct'],interaction_share_pct=vals['interaction_pct'],
     smallest_gain_pct=x.gain_pct.min(),median_gain_pct=x.gain_pct.median(),largest_gain_pct=x.gain_pct.max(),
     n_positive=int((x.gain_pct>0).sum())))
  for k,y in a.groupby('record'):
   stat.append(dict(speed=sp,metric=metric,record=k,event=event[k],**summary(y.gain_pct)))
  for name in ('record','seed'):
   for r in sorted(a[name].unique()):
    h=a[a[name]!=r]
    deletes.append(dict(speed=sp,metric=metric,omitted_factor=name,omitted=str(r),**summary(h.gain_pct)))
  islow=metric in ('PTmin','PT_low_MN')
  for selection,ind in [('largest_gain',a.gain_pct.idxmax()),('controlling_magnitude',a.WE.idxmin()if islow else a.WE.idxmax())]:
   row=a.loc[ind].to_dict()
   rules.append(dict(selection=selection,**row,event=event[row['record']],miss_of_controlling_pct=100*abs(1-row['WE']/(a.WE.min()if islow else a.WE.max()))))
 out['parked_group']=pd.DataFrame(grp)
 out['parked_record']=stat;out['parked_controls']=rules;out['parked_loo']=deletes
 out['parked_effects']=pd.DataFrame(grp).groupby(['speed','metric']).agg(wind_quake_pairs=('wind','size'),
    median_polarity_pct=('polarity_total_rel_pct','median'),median_onset_pct=('onset_total_rel_pct','median'),
    median_interaction_pct=('interaction_rel_pct','median'),median_interaction_share_pct=('interaction_share_pct','median'),
    always_above=('n_positive',lambda s:(s==6).sum()),mixed=('n_positive',lambda s:((s>0)&(s<6)).sum()),never_above=('n_positive',lambda s:(s==0).sum())).reset_index()
 # Compare 24-direction screening only at the RNA, never substitute stress extrema.
 h=table(S/'angles_wind_eq.csv');single=table(S/'angles_rna7.csv')
 original=chk[(chk.onset_s==30)&(chk.deg==0)]
 h=h.merge(single,on=['eq','deg'],suffixes=('','_pure'),validate='m:1').merge(original[['wind','record','U_w_m','A_w_mps2']].rename(columns={'record':'eq'}),on=['wind','eq'],validate='m:1')
 assert len(h)==2520
 angular=[]
 for (wind,rec),sub in h.groupby(['wind','eq']):
  assert list(sorted(sub.deg))==list(range(0,360,15))
  for k,t in [('U','U_w_m'),('A','A_w_mps2')]:
   a=sub.sort_values('deg')
   y=a[k].to_numpy().reshape(2,12).T
   vv=two(y)
   g=100*(a[k]/np.maximum(a[t],a[k+'_pure'])-1.)
   angular.append(dict(wind=wind,speed=int(wind[1:3]),record=rec,event=event[rec],metric=k,
        miss_if_0_or_180_pct=100*(1.-y[0].max()/y.max()),
        polar_reversal_max_pct=100*np.max(np.ptp(y,axis=1)/np.max(y,axis=1)),
        axis_rel_pct=vv['first_total_rel_pct'],polarity_rel_pct=vv['second_total_rel_pct'],interaction_rel_pct=vv['interaction_rel_pct'],
        gain_min_pct=g.min(),gain_median_pct=g.median(),gain_max_pct=g.max(),n_gains=int((g>0.).sum())))
 out['parked_angle24']=angular
 # Event-block influence within each design. Never pool different hazard or wind definitions.
 odb=out['operating'];odb=odb[odb.window=='full']
 eventrows=[]
 for label,sub,metrics in [('operating',odb,['U_m','A_abs_mps2','inner_VM_MPa','outer_VM_MPa']),
     ('parked40',z[(z.speed==40)],['U160','A160','C31_dM','FL_dM','S01_dM','inner','outer']),
     ('parked50',z[(z.speed==50)],['U160','A160','C31_dM','FL_dM','S01_dM','inner','outer'])]:
  for k in metrics:
   a=sub[sub.metric==k]
   for ev in ['none']+sorted(set(event.values())):
    s=a[~a.record.map(event).eq(ev)]
    v=s.loc[s.WE.idxmax()]
    eventrows.append(dict(design=label,metric=k,omitted_event=ev,
       omitted_record=' | '.join(sorted(set(a.record)-set(s.record))),cells=len(s),control_wind=v.wind,
       control_record=v.record,maximum=v.WE,drop_from_full_pct=100*(1-v.WE/a.WE.max()),
       median_gain_pct=s.gain_pct.median(),n_above=(s.gain_pct>0.).sum()))
 out['event_deletion']=pd.DataFrame(eventrows)
def main():
 dest=dpath();out={}
 earthquake(out);operating(out);parked(out)
 dest.mkdir()
 for key,records in out.items():write(dest/(key+'.csv'),records)
 manifest(dest)
 print('CHECKS OK',dest,{k:len(v)for k,v in out.items()})
if __name__=='__main__':main()
