from pathlib import Path as P
import urllib.request,hashlib,json
for v,sha,name in [('v32','a6f766aca66578fe08197e95b9aef0d3539145e4','manuscript-advisor-v32.json'),('v31','0ea88380ec8889825d11259fbee9cb8e0ed2822c','latest-manuscript.json')]:
 url="https://raw.githubusercontent.com/g2066203208-beep/voxel-frontier/"+sha+"/public/thesis-studio/editor-data/"+name
 try:
  x=urllib.request.urlopen(url,timeout=22).read()
  d=json.loads(x)
  print(v,len(x),hashlib.sha256(x).hexdigest(),list(d)[:7],len(d.get('chapters',[])))
  P(v+'.json').write_bytes(x)
 except Exception as e:print(e)