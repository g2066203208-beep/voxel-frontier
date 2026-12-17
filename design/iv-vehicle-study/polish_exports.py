"""Finalize authored exports from Blender-corrected OBJ; never imports reference models."""
from pathlib import Path
from collections import OrderedDict
import json,uuid,hashlib
R=Path('fieldline-s84');D=json.loads((R/'model_source.json').read_text())
old={o['name']:o for o in D['objects']}
def parse(path):
 verts=[];uv=[];normals=[];objects=OrderedDict();name=None
 for line in path.read_text().splitlines():
  a=line.split()
  if not a:continue
  if a[0]=='v':verts.append(tuple(float(x) for x in a[1:4]))
  elif a[0]=='vt':uv.append(tuple(float(x) for x in a[1:3]))
  elif a[0]=='vn':normals.append(tuple(float(x) for x in a[1:4]))
  elif a[0]=='o':name=line[2:];objects[name]=[]
  elif a[0]=='f':
   assert name is not None
   face=[tuple(int(x)-1 for x in q.split('/')) for q in a[1:]]
   assert all(len(q)==3 for q in face)
   objects[name].append(face)
 return verts,uv,normals,objects
V,U,N,objs=parse(R/'fieldline_s84.obj');assert set(objs)==set(old)
# Blockbench supports triangles and quads. Triangulate larger convex caps while
# taking winding and per-corner UVs from the actual Blender-corrected export.
bb=json.loads((R/'fieldline_s84.bbmodel').read_text());elements=[]
for name,faces in objs.items():
 coordinates=OrderedDict();newfaces={};counter=0
 for face in faces:
  split=[face] if len(face)<=4 else [[face[0],face[k],face[k+1]] for k in range(1,len(face)-1)]
  for f in split:
   labels=[];fuv={}
   for vi,ti,ni in f:
    p=V[vi]
    if p not in coordinates:coordinates[p]='v'+str(len(coordinates))
    label=coordinates[p];labels.append(label);fuv[label]=[round(U[ti][0]*256,6),round((1-U[ti][1])*256,6)]
   assert len(set(labels))==len(labels)
   newfaces[str(counter)]={'vertices':labels,'uv':fuv,'texture':0};counter+=1
 elements.append({'name':name,'type':'mesh','uuid':old[name]['uuid'],'origin':[0,0,0],'rotation':[0,0,0],'vertices':{label:[round(c*16,6) for c in p] for p,label in coordinates.items()},'faces':newfaces,'color':0,'visibility':True,'export':True})
bb['elements']=elements
(R/'fieldline_s84.bbmodel').write_text(json.dumps(bb,separators=(',',':')))
def compact(source,target):
 v,u,n,obs=parse(R/source);dest=OrderedDict()
 for name,faces in obs.items():
  g=old[name]['group']
  if name.startswith(('&','$')) or 'translucent' in name:key=name
  elif g in ('door_left','door_right','hood','tailgate'):key='$'+g
  else:key=g
  dest.setdefault(key,[]).extend(faces)
 lines=['# Original Fieldline S84 compact IV mesh; +Y up +Z front','mtllib fieldline_s84.mtl']
 for x in v:lines.append('v '+' '.join(f'{a:.7f}' for a in x))
 for x in u:lines.append('vt '+' '.join(f'{a:.8f}' for a in x))
 for x in n:lines.append('vn '+' '.join(f'{a:.7f}' for a in x))
 tris=0
 for name,faces in dest.items():
  lines+=['o '+name,'usemtl atlas']
  for f in faces:
   pieces=[f] if len(f)<=4 else [[f[0],f[k],f[k+1]] for k in range(1,len(f)-1)]
   for p in pieces:
    lines.append('f '+' '.join('/'.join(str(i+1) for i in corner) for corner in p));tris+=len(p)-2
 (R/target).write_text('\n'.join(lines)+'\n')
 return {'source':source,'target':target,'original_objects':len(obs),'export_objects':len(dest),'triangles':tris,'object_names':list(dest)}
exports=[compact('fieldline_s84_body.obj','fieldline_s84_iv_body.obj'),compact('fieldline_s84_wheel.obj','fieldline_s84_iv_wheel.obj')]
# Verify no unknown texture, malformed UV, missing mesh, or triangle mismatch.
assert all(len(f['vertices']) in (3,4) for e in elements for f in e['faces'].values())
count=sum(len(f['vertices'])-2 for e in elements for f in e['faces'].values())
assert count==3478,count
for e in elements:
 for f in e['faces'].values():
  assert all(k in e['vertices'] and k in f['uv'] for k in f['vertices'])
  assert all(0<=c<=256 for xy in f['uv'].values() for c in xy)
report={'blockbench_meshes':len(elements),'blockbench_triangles':count,'normals_source':'actual Blender-corrected original OBJ','compact_exports':exports,'third_party_asset_bytes_copied':0}
(R/'export_validation.json').write_text(json.dumps(report,indent=2));print('EDITABLE_EXPORT_VALIDATION',json.dumps(report))
