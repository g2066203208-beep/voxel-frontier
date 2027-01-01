"""Verify one reversal without the search routines or saved peak indices.
Usage after extraction of the archive: python check_match.py
Compute all eight regional peak fractions directly from the per-tick tables.
"""
from pathlib import Path as P
import hashlib,csv,gzip,json
def read(c):
 root=c+'_W50_30_8F03_whole'
 p=P(root+'.csv.gz');j=json.loads(P(root+'.json').read_text(encoding='utf-8-sig'))
 assert hashlib.sha256(p.read_bytes()).hexdigest()==j['sha256']['.csv.gz']
 assert j['points']==112512
 with gzip.open(p,'rt',encoding='utf-8-sig')as f:d=list(csv.DictReader(f))
 assert len(d)==j['ticks']==21278
 assert all(abs(30.+.005*k-float(r['time_s']))<1.e-7 for k,r in enumerate(d))
 return d
def save(p,r):
 with open(p,'w',encoding='utf-8-sig',newline='')as f:
  w=csv.DictWriter(f,list(r[0]),lineterminator='\n');w.writeheader();w.writerows(r)
def main():
 codes=['A90','S90'];regs=['S','Fi','Fo','Ct'];f={m:read(m)for m in codes}
 a,b=codes;seq=range(len(f[a]))
 cols={(m,r):[float(p[r]) for p in f[m]]for m in codes for r in regs}
 mx={v:max(x)for v,x in cols.items()}
 wh={v:x.index(max(x))for v,x in cols.items()}
 d={m:[100*max(1-cols[m,r][i]/mx[m,r]for r in regs)for i in seq]for m in codes}
 common=[i for i in seq if all(d[m][i]<=1 for m in codes)]
 assert len(common)==6
 t=min(seq,key=lambda i:max(d[m][i]for m in codes))
 assert abs(float(f[a][t]['time_s'])-108.375)<.000001 and t in common
 p=wh[a,'Fo'];assert p==wh[b,'Fo']
 assert f[a][p]['Fo_ip0']==f[b][p]['Fo_ip0']
 exact=mx[b,'Fo']-mx[a,'Fo']; assert exact<-.1
 rows=[]
 for i in sorted(set(common+[p]+list(wh.values()))):
  o=dict(tick=i,t_s=f[a][i]['time_s'],accepted=int(i in common),minimax=int(i==t),fo_max=int(i==p),highest_deficit=max(d[m][i]for m in codes))
  for m in codes:
   o[m+'_loss']=d[m][i]
   for k in regs:
    o[m+'_'+k]=cols[m,k][i]
    o[m+'_'+k+'_ip0']=f[m][i][k+'_ip0']
    o[m+'_'+k+'_deficit']=mx[m,k]-cols[m,k][i]
    o[m+'_'+k+'_loss_pct']=100*(1-cols[m,k][i]/mx[m,k])
  delta=cols[b,'Fo'][i]-cols[a,'Fo'][i]
  o['matched_delta']=delta;o['actual_delta']=exact
  assert abs(delta-exact-o['A90_Fo_deficit']+o['S90_Fo_deficit'])<1e-8
  if i in common:assert delta>0
  rows.append(o)
  print(o['t_s'],o['accepted'],o['minimax'],round(o['highest_deficit'],6),round(delta,6),max((o[m+'_'+r+'_loss_pct'],m,r)for m in codes for r in regs)[1:])
 save('paired_window_check.csv',rows)
 data=dict(ticks=len(seq),points_per_tick=112512,common_time_s=[30+.005*i for i in common],
   chosen_s=30+.005*t,outer_peak_s=30+.005*p,exact=exact,original=mx[a,'Fo'],thickened=mx[b,'Fo'],
   delta_at_minimax=cols[b,'Fo'][t]-cols[a,'Fo'][t],max_loss_pct_at_minimax=max(d[m][t]for m in codes),
   times_within_one_pct={m:sum(x<=1 for x in d[m])for m in codes},two_peaks_same_tick=True)
 P('paired_window_check.json').write_text(json.dumps(data,indent=2),encoding='utf-8')
if __name__=='__main__':main()
