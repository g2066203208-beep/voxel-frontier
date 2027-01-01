"""Pure-Python independent check of stress changes.  Input in MPa.
Use from the directory containing *_explain.csv. No FE software required.
"""
import csv,sys,math,json
from pathlib import Path
from collections import defaultdict

def table(p):
 with Path(p).open(encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))
def fvec(r,s):return tuple(float(r[s+'_'+k])for k in ('rr','yy','tt','ry','rt','yt'))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def plus(a,b):return tuple(x+y for x,y in zip(a,b))
def vm(s):
 a,b,c,d,e,f=s
 return math.sqrt(.5*((a-b)**2+(b-c)**2+(c-a)**2)+3*(d*d+e*e+f*f))
def bilinear(r,u):
 x,y,z,p,q,t=r;a,b,c,d,e,f=u
 return ((x-y)*(a-b)+(y-z)*(b-c)+(z-x)*(c-a))/2+3*(p*d+q*e+t*f)
def check(name):
 Z=defaultdict(dict);resid=[];n=0
 for r in table(name+'_explain.csv'):
  if r['point']=='contrast':continue
  g,h,d,e,p,p1=[fvec(r,k)for k in ('base_G','mod_G','base_D','mod_D','ref_pt','alternate_pt')]
  A=plus(g,d);B=plus(h,e)
  parts=[sub(p1,p),sub(sub(h,p1),sub(g,p)),sub(e,d)]
  terms=[bilinear(plus(A,B),v)/(vm(A)+vm(B)) for v in parts]
  for k,v in zip(['change_tension','change_gravity_after_tension','change_D'],terms):resid.append(abs(v-float(r[k])))
  resid.extend([abs(vm(B)-vm(A)-sum(terms)),abs(sum(terms)-float(r['diff']))])
  Z[r['case']][r['point']]=(vm(A),vm(B),*terms)
  n+=1
 for r in table(name+'_gap.csv'):
  j=0 if r['model']==r['original']else 1
  a=Z[r['case']]['reference'];b=Z[r['case']]['opposite']
  resid.extend([abs(a[j]-float(r['reference_MPa'])),abs(b[j]-float(r['opposite_MPa'])),abs(a[j]-b[j]-float(r['gap_MPa']))])
 assert n==42 and len(Z)==21 and max(resid)<1e-8
 print(name,len(Z),'records,',n,'points, max abs residual (MPa)',max(resid))
if __name__=='__main__':
 for p in sys.argv[1:] or ['AB90']:check(p)
