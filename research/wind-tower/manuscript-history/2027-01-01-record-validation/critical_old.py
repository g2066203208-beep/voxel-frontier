"""Re-evaluate all prior flange frame maxima; transfer complete tensors of all
peak frames and full histories at every controlling point of either design."""
from response import *
import zipfile
def ziparr(z,key,val):
 b=io.BytesIO();np.save(b,np.asarray(val),allow_pickle=False)
 z.writestr(key+'.npy',b.getvalue())
for code in ['G324','G624','C96B']:
 old=P('..')/(code+'_data')
 d=P('saved');out=d/(code+'_critical.zip')
 if out.exists():
  assert filehash(out)==js(out.with_suffix('.json'))['sha256'];continue
 ledger=[]
 with np.load(old/'base.npz')as a:
  G=a['Gravity_F'].astype(float);pos=a['F_xyz'][a['F_cn']-1].mean(1)
  inner=np.repeat(np.hypot(pos[:,0],pos[:,2])<2.35,8)
  assert len(G)==len(inner)
 with zipfile.ZipFile(out.with_suffix('.work'),'w',zipfile.ZIP_DEFLATED,compresslevel=4)as z:
  for name,st in js(old/'receipt.json')['step'].items():
   tag=code.removesuffix('B')+'_'+name.split('_')[0];folder=old/name
   x=np.load(folder/'F.npy',mmap_mode='r')
   t=np.load(folder/'time.npy');b=readcsv(P('..')/(tag+'_clock.csv'));sites=readcsv(P('..')/(tag+'_sites.csv'))
   assert len(t)==len(x)==len(b)==len(sites)
   ids=[];peakframes=[];errors=[]
   for r in ['inner','outer']:
    for c in 'AB':
     ids+=[(int(q[r+'_e'+c])-1)*8+int(q[r+'_ip'+c])-1 for q in sites]
   for c in 'AB':
    for k in ['inner','outer','S01','C31','compression','strand']:
     sel=np.array([float(r[k+'_'+c])for r in b])
     for cutoff in ([0,120]if name.startswith('WE')else[0]):
      peakframes.append(cutoff+int(np.abs(sel[cutoff:]).argmax()))
   ids=np.unique(ids);ii=np.unique(peakframes)
   assert min(ids)>=0 and max(ids)<len(G)
   for i in range(0,len(x),12):
    v=vm((G[None]+x[i:i+12])*1.e-6)
    for k,sub in [('inner',inner),('outer',~inner)]:
     target=np.array([float(q[k+'_B'])for q in b[i:i+12]])
     mark=np.array([(int(q[k+'_eB'])-1)*8+int(q[k+'_ipB'])-1 for q in sites[i:i+12]])
     assert sub[mark].all()
     errors.append(float(np.max(abs(v[:,sub].max(1)-target))))
     errors.append(float(np.max(abs(v[np.arange(len(v)),mark]-target))))
   assert max(errors)<.0001,(code,name,max(errors))
   for lab,ar in [('frame_index',ii),('full_frame_Pa',x[ii]),('ip0',ids),('all_times_at_controls_Pa',x[:,ids]),('t_s',t)]:ziparr(z,name+'/'+lab,ar)
   ledger.append(dict(code=code,step=name,frame_count=len(t),full_fields=ii.tolist(),all_peak_points_of_A_and_B=len(ids),max_error_MPa=max(errors),source_sha256=filehash(folder/'F.npy')))
   print(code,name,ledger[-1]['max_error_MPa'],len(ids),ii,flush=True)
  z.writestr('ledger.json',json.dumps(ledger,indent=1))
 with zipfile.ZipFile(out.with_suffix('.work'))as z:assert z.testzip() is None
 out.with_suffix('.work').rename(out)
 dump(out.with_suffix('.json'),dict(verified=True,sha256=filehash(out),bytes=out.stat().st_size,steps=ledger))
 print('checked',code,out.stat().st_size,flush=True)
