"""Read only. Compare the same 21 earthquake records on identical geometry pairs.
Fo is searched through the entire history and the two material points at the
original outer flange peak are additionally compared at the same instant.
C22avg is the maximum over time and the 48 matched physical half-wall volumes.
Pressure is negative. Stress in MPa, moment in MN m, angles in degrees.
"""
import csv,sys,json,math,statistics as st
from pathlib import Path as P
from collections import Counter
def read(stem):
 with P(stem+'.csv').open(encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))
def write(stem,rows):
 with P(stem+'.csv').open('w',encoding='utf-8-sig',newline='')as f:
  w=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
  w.writeheader();w.writerows(rows)
def dist(a,b):return abs((a-b+180.)%360.-180.)
def one(x,**cols):
 a=[v for v in x if all(v[k]==s for k,s in cols.items())]
 assert len(a)==1,cols
 return a[0]
def key(d,k):return float(d[k])
def close(a,b,tol=2e-5):assert abs(a-b)<tol,(a,b)
def stats(u):
 return dict(n=len(u),median=st.median(u),mean=st.mean(u),lo=min(u),hi=max(u),up=sum(x>.0001 for x in u),down=sum(x<-.0001 for x in u),up_tenth=sum(x>.1 for x in u),down_tenth=sum(x<-.1 for x in u))
def paired(tag,a,b):
 c,d=[read(m+'_mesh_check')for m in (a,b)]
 gap,points,terms,zones=[read(tag+'_'+k) for k in ('gap','points','explain','zone')]
 assert len(c)==len(d)==21 and len(set(j['record'] for j in c))==21
 rows=[]
 for x in c:
  k=x['record'];h='8'+k;y=one(d,record=k)
  assert x['model']==a and y['model']==b and x['layers']==y['layers']and x['form']==y['form']
  p,q=[one(gap,model=m,case=h) for m in (a,b)]
  r=one(terms,case=h,point='contrast')
  z=one(zones,record=k,source='reconstructed')
  def get(m,pt):return one(points,model=m,case=h,point=pt)
  ref=get(a,'reference');opp=get(a,'opposite');control=get(b,'new_control')
  close(key(x,'Fo_s'),key(p,'t_s'));close(key(x,'Fo'),key(p,'peak_at_t'))
  close(key(x,'Fo_element'),key(ref,'element'));close(key(x,'Fo_ip'),key(ref,'ip'))
  close(dist(key(ref,'angle'),key(opp,'angle')),180)
  close(key(x,'C22avg'),key(z,'peak0'));close(key(y,'C22avg'),key(z,'peak1'))
  close(key(x,'C22_s'),key(z,'t0'));close(key(y,'C22_s'),key(z,'t1'))
  row=dict(pair=tag,original=a,modified=b,form=x['form'],layers=x['layers'],record=k,level=k[0])
  for f in ('first_Hz','U_top','MF_magnitude','S','Fi','Fo','Ct','C22avg','outer_urad','inner_urad','area_urad','beam_urad','outer_L2_pct','area_L2_pct','outer_miss_M_pct','area_miss_M_pct'):
   l0,l1=key(x,f),key(y,f);row[f+'_0']=l0;row[f+'_1']=l1;row[f+'_diff']=l1-l0
  row.update(Fo_t0=key(x,'Fo_s'),Fo_t1=key(y,'Fo_s'),first_deg=key(p,'first'),opposite_deg=key(p,'second'),peak_at_t_deg=key(q,'leader_deg'),move_at_t_deg=dist(key(q,'leader_deg'),key(p,'first')),
    control_time_change=key(y,'Fo_s')-key(x,'Fo_s'),gap0=key(p,'gap_MPa'),gap1=key(q,'gap_MPa'),
    delta_PT=key(r,'change_tension'),delta_G=key(r,'change_gravity_after_tension'),delta_dyn=key(r,'change_D'),
    gap_swap=int(key(q,'gap_MPa')<-.0001),opposite_at_t=int(q['opposite_leads']),
    peak_at_opposite=int(y['Fo_element']==opp['element'] and y['Fo_ip']==opp['ip']),
    peak_same_point=int(y['Fo_element']==ref['element'] and y['Fo_ip']==ref['ip']),
    fixed_point=key(q,'reference_MPa')-key(p,'peak_at_t'),
    relocation=key(q,'peak_at_t')-key(q,'reference_MPa'),
    later_search=key(y,'Fo')-key(q,'peak_at_t'))
  close(row['gap1']-row['gap0'],row['delta_PT']+row['delta_G']+row['delta_dyn'])
  close(row['Fo_diff'],row['fixed_point']+row['relocation']+row['later_search'])
  assert row['gap0']>=-1.e-6 and row['later_search']>-1.e-5 and row['relocation']>-1.e-5
  assert int(control['element']==opp['element']and control['ip']==opp['ip'])==row['opposite_at_t']
  for m in ['outer_fit_total','outer_loc_total','outer_loc_PT','outer_loc_G','outer_loc_dyn','space','time']:
   row['zone_'+m]=key(z,m)
  close(row['C22avg_diff'],sum(row['zone_'+f] for f in ['outer_fit_total','outer_loc_total','space','time']))
  rows.append(row)
 return rows
def main(q):
 pairs=[('AB90','A90','B90'),('R90','RA9','RB9'),('I90','IA9','IB9')][:q]
 tab=[];summary=[];cross=[]
 for tag,a,b in pairs:
  blocks=paired(tag,a,b);tab.extend(blocks)
  for m in blocks[0]:
   if m not in ('pair','original','modified','record','form','layers','level'):
    summary.append(dict(pair=tag,quantity=m,**stats([r[m]for r in blocks])))
  print(tag,[(k,sum(r[k]for r in blocks))for k in ('gap_swap','opposite_at_t','peak_at_opposite','peak_same_point')])
  print(tag,[(r['record'],round(r['gap0'],4),round(r['gap1'],4)) for r in blocks if r['gap_swap']or r['record']in ('D07','R04','R03')])
 if q>1:
  for r in tab[21:]:
   u=one(tab,pair='AB90',record=r['record'])
   rec=dict(pair=r['pair'],record=r['record'])
   for key0 in ('MF_magnitude','U_top','Ct','C22avg','Fo','Fi','S','first_Hz','area_urad','outer_urad'):
    for suf in ['_0','_1']:
     k=key0+suf
     rec[k+'_relative_pct']=100*(r[k]/u[k]-1)
    k=key0+'_diff';rec[k+'_difference']=r[k]-u[k]
    rec[k+'_sign_flip']=int(r[k]*u[k]<0 and min(abs(r[k]),abs(u[k]))>.0001)
   rec['reference_angle_change']=dist(r['first_deg'],u['first_deg'])
   rec['peak_time_change']=r['Fo_t0']-u['Fo_t0']
   cross.append(rec)
  for tag,_,_ in pairs[1:]:
   for m in list(cross[0])[2:]:
    summary.append(dict(pair=tag,quantity=m,**stats([r[m] for r in cross if r['pair']==tag])))
 dest='grid' if q==3 else 'trialgrid'+str(q)
 write(dest+'_pairs',tab);write(dest+'_summary',summary)
 if cross:write(dest+'_comparison',cross)
 assert len(tab)==q*21
 print(len(tab),'paired records over',q,'mesh types, checks OK')
if __name__=='__main__':main(int(sys.argv[1]) if len(sys.argv)>1 else 3)