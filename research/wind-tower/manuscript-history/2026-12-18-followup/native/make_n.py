from make_pt import *
def part(s,n):return re.search(r'(?ms)^\*Part, name='+n+r'\n.*?^\*End Part',s)[0]
def build():
 p=P('mother.inp');s=p.read_text()
 assert sha(p)=='63d63135215bcc8bb46e1b7ce3c624b1a93aeccf95bbbeb552aa27bae0f87cf6'
 x=re.sub(r'(?im)^\*Amplitude,.*\n[^*]*','',s.split('*Step, name=MODAL_30')[0])
 assert x.count('*Step,')==2 and '1.28e+09' in x and x.count('*Equation')==108
 for t,fy in [(100,360),(120,340)]:
  b=P('native/B%d/probe.inp'%t); assert sha(b)==json.load(open(b.parent/'source.json'))['probe_sha']
  z=b.read_text()
  y=x
  for n in ['FLANGE_SOLID','PT_36X15P2']:
   if t==100: assert part(s,n)==part(z,n)
   y=y.replace(part(s,n),part(z,n))
  for m in ['Q355_FLANGE_PLATE_T100','Q355_AR_MACHINED_BLANK_T120']:y=y.replace(m,'Q420N_TEST_%d'%t)
  assert y.count('Q420N_TEST_')==2 and y.count(' 3.15e+08,0.')==1
  y=y.replace(' 3.15e+08,0.',' %.2fe+08,0.'%(fy/100))
  assert y[y.index('*Initial Conditions, type=STRESS'):]==x[x.index('*Initial Conditions, type=STRESS'):]
  save('N%d'%t,y,dict(R4_K05=sha(p),geom_B=sha(b),fy_MPa=fy,E_GPa=206.,hardening='perfect plasticity, uncalibrated sensitivity',steps='original PT_BALANCE and Gravity only, seismic amplitudes and perturbations removed',PT0_MPa=1280,thickness_mm=t))
if __name__=='__main__':build()
