from pathlib import Path
import csv, numpy as np,hashlib,json
root=Path('../I7R6')
def read(p):return np.loadtxt(p,delimiter=',',skiprows=1)
rows=[]
for row in csv.DictReader(open(root/'verified.csv')):
 k,m=row['record'],row['model'];name=k+'_'+m
 d=root/name if k!='TCU068' else Path('.' if m=='A100' else '../IR120_TCU068')
 v=d/'audit_v2'
 if not (v/'report.json').exists():continue
 assert (d/'odb.sha256').read_text().strip().lower()==row['odb_sha256'].lower()
 f=read(v/'flange_all.csv');s=read(v/'S_envelope.csv');c=read(v/'C_envelope.csv');t=read(v/'PT36.csv')
 assert len(t)==36 and len(list(csv.DictReader(open(v/'height.csv'))))==36
 assert abs(f[:,7].max()-float(row['flange_MPa']))<0.002
 assert abs(f[f[:,5]>=2.35,7].max()-float(row['outer_MPa']))<0.002
 for label,a in [('inner_VM',f[f[:,5]<2.35]),('outer_VM',f[f[:,5]>=2.35]),('S01_VM',s),('C31_P1',c)]:
  z=a[a[:,7].argmax()]
  rows.append([name,label,*z[:5],z[7],z[8]])
 z=t[t[:,9].argmax()];rows.append([name,'PT_axial_max',z[0],'','','','',z[9],z[10]])
 z=t[t[:,7].argmin()];rows.append([name,'PT_axial_min',z[0],'','','','',z[7],z[8]])
 print(name,flush=True)
with open('screen_peaks_%02d.csv'%(len(rows)//6),'w',newline='') as h:
 w=csv.writer(h);w.writerow('case,metric,element,ip,X_m,Y_m,Z_m,MPa,t_s'.split(','));w.writerows(rows)

