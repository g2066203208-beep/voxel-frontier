"""Use standard-library arithmetic only. Input stress components in MPa."""
import csv,math
def rows(s):
 with open(s+'.csv',encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))
components=['xx','yy','zz','xy','xz','yz']
def x(v):return [float(v[a])for a in components]
def combine(a,b,k=1):return [p+k*q for p,q in zip(a,b)]
def inner(a,b):
 return .5*sum((a[i]-a[j])*(b[i]-b[j])for i,j in [(0,1),(1,2),(2,0)])+3*sum(v*u for v,u in zip(a[3:],b[3:]))
def vm(v):return math.sqrt(inner(v,v))
d=rows('matched_fields')
assert len(d)==12
checks=[]
for r in rows('matched_parts'):
 ts=r['time']
 def step(m):return {u['field']:x(u)for u in d if u['model']==m and u['t_s']==ts}
 terms=step('A90');variant=step('S90')
 def tot(a):return [sum(p)for p in zip(*a.values())]
 A=tot(terms);B=tot(variant)
 assert len(terms)==len(variant)==3
 for t in terms:
  val=inner(combine(A,B),combine(variant[t],terms[t],-1))/(vm(A)+vm(B))
  checks.append(abs(val-float(r[t])))
 checks.extend([abs(vm(B)-vm(A)-float(r['diff'])),abs(vm(A)-float(r['base'])),abs(vm(B)-float(r['after']))])
print(len(checks),max(checks));assert len(checks)==12 and max(checks)<1.e-8
