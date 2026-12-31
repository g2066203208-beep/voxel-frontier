from pathlib import Path as P
import csv,hashlib,zipfile,json
from PIL import Image
def archive(filename,files):
 with zipfile.ZipFile(filename,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
  for f in files:
   f=P(f)
   z.writestr(zipfile.ZipInfo(f.name,(2026,12,31,12,0,0)),f.read_bytes(),compress_type=zipfile.ZIP_DEFLATED)
 with zipfile.ZipFile(filename) as z:
  assert z.testzip() is None
  for f in files:assert z.read(P(f).name)==P(f).read_bytes()
 print(filename,P(filename).stat().st_size)
def run():
 N=P('native')
 files=[];pairs={};err=[];der=[]
 for p in sorted(N.glob('*.json')):
  if p.stem.endswith('_delta'):show=True;bucket='difference'
  else:show=False;bucket=p.stem[:3]+(''if p.stem.startswith('C96')else '4')
  nm=bucket+'_maps.zip'
  data=json.loads(p.read_text())
  for v in data:
   f=N/v['image']
   with Image.open(f) as im:
    assert im.size==(2400,1400);im.verify()
   if show:
    value=v['delta_MPa'];der.append(v['field_max_error'])
    label=v['case'];key='at original outer-zone peak, fixed IP'
   else:
    value=v['tabulated_MPa'];err.append(abs(v['tabulated_MPa']-v['checked_MPa']))
    label=v['model']+'_'+v['step'];key='own peak'
    pairs.setdefault((label.split('_')[0][:-1],v['step'],v['region']),[]).append([v[k] for k in ['frame','element','ip','limits_MPa']])
   files.append(dict(archive=nm,image=f.name,case=label,source=key,time_s=v['time_s'],frame=v['frame'],region=v['region'],part=v['part'],element=v['element'],ip=v['ip'],value_MPa=value,sha256=hashlib.sha256(f.read_bytes()).hexdigest(),metadata=p.name))
 assert len(files)==48 and len(pairs)==16 and all(len(u)==2 and u[0]==u[1] for u in pairs.values())
 for nm in set(v['archive'] for v in files):
  names=sorted({v[k]for v in files if v['archive']==nm for k in ['metadata','image']})
  archive(nm,[N/n for n in names])
 with open('figures_index.csv','w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fieldnames=files[0]);w.writeheader();w.writerows(files)
 print('native',max(err),'diff',max(der))
 archive('paired_tensors.zip',['interaction_tensors.csv','interaction_all.csv'])
 archive('field_changes.zip',sorted(P('.').glob('*_delta.npz')))
if __name__=='__main__':run()
