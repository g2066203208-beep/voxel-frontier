"""Read a released WT52 archive without Abaqus. Read-only, portable, Python 3.9+.

  python read_verified.py F103844 --check
  python read_verified.py W01 --frame 2171
  python read_verified.py W06 --at 88.5 --arrays

Place downloaded ZIP parts in evidence/ or supply --dir. --check needs all the
parts for the requested case. --frame / --at alone need only its peaks ZIP.
--arrays also needs NumPy, the matched motion/solids ZIPs and structure ZIP.
"""
import argparse, csv, hashlib, io, json, math, zipfile
from pathlib import Path

ROOT=Path(__file__).resolve().parent
def require(ok,why):
 if not ok:raise ValueError(why)
def digest(f):
 h=hashlib.sha256()
 with f.open('rb') as z:
  for b in iter(lambda:z.read(2**20),b''):h.update(b)
 return h.hexdigest()
class Readback:
 def __init__(self,k,folder,records):
  require(k in ('F103844','C31C70','STEEL40','CONC10','GRADE400','W06','W01'),'unknown case')
  self.case=k;self.folder=Path(folder)
  self.data=json.loads((Path(records)/(k+'.json')).read_text('utf-8-sig'))
  require(self.data['case']==k,'wrong record')
  self.count=self.data['frame_count']
  self.parts={q['name']:q for q in self.data['drive_parts']}
  require(len(self.parts)==len(self.data['drive_parts']),'duplicate filenames')
  for name in self.parts:
   require(name.startswith(k+'_') and name.endswith('.zip') and '/' not in name and '\\' not in name,'wrong file name')
  self.checked=set()
 def open(self,name):
  d=self.parts[name]
  f=self.folder/name
  if not f.is_file():raise FileNotFoundError(str(f)+'   '+d['url'])
  if name not in self.checked:
   require(f.stat().st_size==d['size'] and digest(f)==d['sha256'],'checksum '+name)
   self.checked.add(name)
  return zipfile.ZipFile(f,'r')
 def all_parts(self):
  k=self.case
  for group in ('motion','solids'):
   end=0
   for d in sorted([p for p in self.parts.values()if p.get('group')==group],key=lambda p:p['first']):
    require(d['first']==end and d['stop']>end,'time gap in '+group)
    end=d['stop']
   require(end==self.count,'incomplete '+group)
  for name,d in self.parts.items():
   with self.open(name) as f:
    require(f.testzip() is None,'CRC '+name)
    require(len(set(f.namelist()))==len(f.namelist()),'duplicate entries in '+name)
    if d.get('group'):
     a=json.loads(f.read('frames.json'))
     require((a['case'],a['frame_start'],a['frame_stop'])==(k,d['first'],d['stop']),'part range '+name)
     required=(['U_ring','A_ring','RF','S_PT','E_PT']if d['group']=='motion' else ['S_tower','E_tower'])
     require(all(key+'.npy' in f.namelist()for key in required),'missing arrays '+name)
    elif name==k+'_structure.zip':
     require(json.loads(f.read('meta.json'))['frames']==self.count,'metadata')
     require(set(['geometry.npz','history.npz','modal_U.npz','preload.npz','time.npy'])<=set(f.namelist()),'structure')
    elif name==k+'_native.zip':
     require(sum(p.endswith('.png')for p in f.namelist())==self.data['native_png'],'plots')
     require(hashlib.sha256(f.read('run.inp')).hexdigest()==self.data['input_sha256'],'input')
    elif name==k+'_peaks.zip':
     require(all(('flange_signed_frame_%05d.npz'%n)in f.namelist()for n in self.data['flange_tensor_frames']),'flange')
  rows=self.rows()
  return dict(case=k,parts=len(self.parts),frames=len(rows),native_png=self.data['native_png'],sha256_and_crc='OK')
 def rows(self):
  with self.open(self.case+'_peaks.zip') as z:
   rows=list(csv.DictReader(io.StringIO(z.read('per_frame.csv').decode('utf-8-sig'))))
  require(len(rows)==self.count and all(int(v['frame'])==j for j,v in enumerate(rows)),'frame number')
  tt=[float(q['t_s'])for q in rows]
  require(all(a<b for a,b in zip(tt,tt[1:]))and abs(tt[0])<1e-8 and abs(tt[-1]-self.data['frame_max_s'])<1e-8,'frame time')
  require(all(math.isfinite(float(v))for q in rows for v in q.values()),'non-finite')
  return rows
 def part(self,group,index):
  d=[x for x in self.parts.values() if x.get('group')==group and x['first']<=index<x['stop']]
  require(len(d)==1,'missing or overlapping range')
  return d[0]
 def frame_arrays(self,index):
  """Return raw signed increments, motion and stress/strain at one stored frame."""
  import numpy as np
  data={}
  with self.open(self.case+'_structure.zip')as z:
   meta=json.loads(z.read('meta.json'))
   times=np.load(io.BytesIO(z.read('time.npy')),allow_pickle=False)
   require(times.size==self.count,'time count')
  for group in ('motion','solids'):
   p=self.part(group,index)
   with self.open(p['name']) as z:
    for name in z.namelist():
     if not name.endswith('.npy'):continue
     with z.open(name)as f:
      val=np.lib.format.read_array(f,allow_pickle=False)
     key=name[:-4]
     require(list(val.shape)==[p['stop']-p['first']]+meta['cache_shapes'][key],key+' shape')
     data[key]=val[index-p['first']].copy()
     del val
  if index in self.data['flange_tensor_frames']:
   with self.open(self.case+'_peaks.zip')as z:
    with np.load(io.BytesIO(z.read('flange_signed_frame_%05d.npz'%index)),allow_pickle=False) as x:
     require(int(x['frame'])==index and abs(float(x['time_s'])-times[index])<1e-6,'flange time')
     data['flange_deltaS_Pa']=x['deltaS_Pa']
  require(all(np.isfinite(v).all() for v in data.values()),'non-finite values')
  return meta,times[index],data
def main():
 p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
 p.add_argument('case',nargs='+');p.add_argument('--dir',type=Path,default=ROOT/'evidence')
 p.add_argument('--records',type=Path,default=ROOT/'cases')
 p.add_argument('--check',action='store_true')
 g=p.add_mutually_exclusive_group();g.add_argument('--frame',type=int);g.add_argument('--at',type=float)
 p.add_argument('--arrays',action='store_true')
 a=p.parse_args()
 for k in a.case:
  lib=Readback(k,a.dir,a.records)
  if a.check:print(json.dumps(lib.all_parts()),flush=True)
  if a.frame is None and a.at is None:
   if a.check:continue
   print(k,lib.count,'frames. Flange fields at',lib.data['flange_tensor_frames']);continue
  rows=lib.rows()
  if a.frame is None:
   require(0<=a.at<=float(rows[-1]['t_s'])+1e-5,'time outside stored history')
   i=min(range(len(rows)),key=lambda j:abs(a.at-float(rows[j]['t_s'])))
  else:i=a.frame
  require(0<=i<len(rows),'frame out of range')
  print(k,json.dumps(rows[i],indent=2))
  if a.arrays:
   m,t,d=lib.frame_arrays(i)
   require(abs(t-float(rows[i]['t_s']))<1e-7,'frame time')
   print(m['step'],float(t),{n:x.shape for n,x in d.items()})
if __name__=='__main__':main()
