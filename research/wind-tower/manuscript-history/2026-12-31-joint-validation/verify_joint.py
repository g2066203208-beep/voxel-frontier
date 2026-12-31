"""Python 3 standard library only. Run in the results folder. Reads the archived tensors, no Abaqus required."""
import csv,io,zipfile,math,hashlib,json
from pathlib import Path
def archive(filename,entry):
 with zipfile.ZipFile(filename) as f:
  assert f.testzip() is None
  return list(csv.DictReader(io.StringIO(f.read(entry).decode('utf-8-sig'))))
def dev(v):
 m=sum(v[:3])/3
 return [x-m if i<3 else x for i,x in enumerate(v)]
def inner(a,b):
 return 1.5*sum(x*y*(1 if i<3 else 2) for i,(x,y) in enumerate(zip(dev(a),dev(b))))
def q(v):return math.sqrt(inner(v,v))
def add(x,y):return list(map(sum,zip(x,y)))
def verify():
 assert __debug__
 src=archive('paired_tensors.zip','interaction_tensors.csv')
 dest=archive('paired_tensors.zip','interaction_all.csv')
 pk=list(csv.DictReader(open('interaction_peaks.csv',encoding='utf-8-sig')))
 assert len(src)==len(dest)==2108 and len(pk)==6
 err=0
 for a,b in zip(src,dest):
  assert all(a[k]==b[k]for k in ['case','frame','element','ip'])
  g,h,d,e=[[float(a[k+s]) for s in ['11','22','33','12','13','23']]for k in ['GA','GB','DA','DB']]
  A=q(add(g,d));B=q(add(h,e));den=A+B
  terms=[(inner(h,h)-inner(g,g))/den,(inner(e,e)-inner(d,d))/den,2*(inner(h,e)-inner(g,d))/den]
  err=max(err,abs(sum(terms)-(B-A)),abs(float(b['delta_total_fixed'])-(B-A)),abs(B-A+float(b['relocation'])-float(b['delta_peak'])))
  for k,x in zip(['total_A','total_B_fixed','delta_G','delta_D','grav_term','dyn_term','cross_term'],[A,B,q(h)-q(g),q(e)-q(d)]+terms):
   err=max(err,abs(float(b[k])-x))
  if int(b['original_outer_peak']):
   assert int(b['peak_moved'])==0
   assert b in pk
 assert err<1e-8
 w=archive('shell_data.zip','wall_clock.csv')
 assert len(w)==4*421
 for c in ['G648','C96','R4','I4']:
  s=[r for r in w if r['case']==c];assert len(s)==421
  assert all(float(u['B'])<float(u['A'])-.0001 for u in s)
  r=max(s,key=lambda k:float(k['A']))
  assert r==max(s,key=lambda k:float(k['B'])) and float(r['t_s'])==59.25 and int(r['original_parent'])==int(r['modified_parent'])==162
  print(c,round(float(r['A']),6),round(float(r['B']),6))
 index=list(csv.DictReader(open('figures_index.csv',encoding='utf-8-sig')))
 assert len(index)==48 and len(set(v['image']for v in index))==48
 for nm in {r['archive']for r in index}:
  with zipfile.ZipFile(nm) as f:
   assert f.testzip() is None
   for r in index:
    if r['archive']==nm:
     assert hashlib.sha256(f.read(r['image'])).hexdigest()==r['sha256']
 print('Verified',len(index),'native exports,',len(src),'paired integration point checks,',len(w),'sector envelopes. Maximum residual',err,'MPa')
if __name__=='__main__':verify()
