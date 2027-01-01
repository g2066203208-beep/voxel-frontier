"""Independent comparisons to peak tables, existing component split and the
independent concrete axial stress projection. Empirical counts, not probabilities. Units MPa, m, s.
A/B only postprocessing precedes final four-design check.
"""
from pathlib import Path as P
import csv,math,sys,json,statistics as st,collections
def rows(s):
 with P(s+'.csv').open(encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))
def write(name,rr):
 with P(name).open('w',encoding='utf-8-sig',newline='')as f:
  w=csv.DictWriter(f,rr[0].keys(),lineterminator='\n')
  w.writeheader();w.writerows(rr)
def keyrows(s):return {a['key']:a for a in rows(s)}
def check(sources,out):
 direct=keyrows('B90_all_concrete')
 raw={c:keyrows(c+'_all_cases') for c in ('A90','S90','B90')+ (('T90',) if len(sources)==1 else ())}
 maxe=collections.defaultdict(float);rr=[];summary=[];n=0
 def eq(k,x,y):
  v=abs(x-y);assert v<5e-6,(k,x,y);maxe[k]=max(maxe[k],v)
 for c in sources:
  for r in rows(c+'_wall'):
   n+=1
   id=r['design'];tag=r['metric'];k=r['key'];a=raw['A90'][k];b=raw[id][k]
   v=lambda z:float(r[z])
   eq('apex0',v('peak0'),float(a[tag]));eq('apex1',v('peak1'),float(b[tag]))
   eq('index',v('orig_index'),float(a[tag+'_ip0']))
   eq('five_terms',sum(v(d)for d in ('geometry','section_loads','residual_axial','other_components','migration')),float(b[tag])-float(a[tag]))
   eq('axial_projection',v('geometry')+v('section_loads'),v('sign')*(v('fit1')-v('fit0')))
   eq('local_three_steps',sum(v(d)for d in ('residual_PT','residual_G','residual_dyn')),v('residual_axial'))
   if id=='B90'and tag=='Ct':
    d=direct[k];eq('second_concrete_method',v('residual_axial'),float(d['d_residual']))
    eq('second_section_method',v('geometry')+v('section_loads'),float(d['d_membrane'])+float(d['d_bending']))
   if r['category'] not in ('WE','E','W'):continue
   if id!='T90'and (id=='S90')!=(tag=='S'):continue
   z=dict(design=id,metric=tag,category=r['category'],key=k,elevation_m=v('elevation'),original_time_s=float(a[tag+'_s']),original_index=v('orig_index'))
   z.update({s:v(s) for s in ('axial0','axial1','fit0','fit1','peak0','peak1','shape_N','shape_M','geometry','section_loads','residual_PT','residual_G','residual_dyn','residual_axial','other_components','migration','change')})
   z.update(nominal=v('geometry')+v('section_loads'))
   rr.append(z)
 for id,tag in sorted(set((r['design'],r['metric'])for r in rr)):
  for cat,num in [('W',3),('E',63),('WE',378)]:
   r=[p for p in rr if (p['design'],p['metric'],p['category'])==(id,tag,cat)]
   assert len(r)==num
   row=dict(design=id,metric=tag,category=cat,n=num)
   for z in ('nominal','geometry','section_loads','residual_axial','other_components','migration','change','shape_N','shape_M','residual_PT','residual_G','residual_dyn'):
    ar=[v[z]for v in r];row[z]=st.fmean(ar)
    for s,f in [('median',st.median),('lo',min),('hi',max)]:row[z+'_'+s]=f(ar)
    row[z+'_down']=sum(a<-.0001 for a in ar);row[z+'_up']=sum(a>.0001 for a in ar)
   for s in ('axial0','fit0','axial1','fit1'):row[s+'_negative']=sum(a[s]<0 for a in r)
   if cat=='WE':print(id,tag,'nominal rose',row['nominal_up'],'negative nominal',row['fit0_negative'],'drop',row['change_down'])
   summary.append(row)
 assert n==len(raw['A90'])*2*(len(raw)-1)
 write(out+'_rows.csv',rr);write(out+'_means.csv',summary)
 info=dict(n_input=n,n_reported=len(rr),max_errors=dict(maxe))
 P(out+'_check.json').write_text(json.dumps(info,indent=1)+'\n',encoding='utf-8')
 print(info)
if __name__=='__main__':
 check(sys.argv[2:],sys.argv[1])
