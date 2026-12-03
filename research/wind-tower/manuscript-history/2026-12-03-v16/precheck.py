from pathlib import Path
import zipfile,subprocess,time,json,re,hashlib
w=Path('work/v16/formal').resolve();w.mkdir(exist_ok=True)
inputs=[('NTM_EQ01',zipfile.ZipFile('outputs/BF8_EQ01_review/BF8_EQ01_native.zip').read('BF8_EQ01.inp'))]+[(f'ETM_EQ{i}',Path(f'outputs/简化论文定稿审阅/native/BF8_ETM_EQ{i}.inp').read_bytes()) for i in ['04','05']]
results=[]
for k,data in inputs:
 path=w/k;path.mkdir(exist_ok=True);eol=b'\r\n' if b'\r\n' in data else b'\n'
 i=data.lower().rindex(b'*end step');extra=eol.join([b'** Joint displacement at each converged dynamic increment',b'*Output, field, frequency=1',b'*Contact Output',b'CDISP',b''])
 new=data[:i]+extra+data[i:];assert new[:i]+new[i+len(extra):]==data
 (path/(k+'.inp')).write_bytes(new)
 with (path/'check.log').open('w') as f:
  start=time.monotonic();p=subprocess.run(['cmd','/c','abaqus','job='+k,'datacheck','cpus=4','interactive'],cwd=path,stdout=f,stderr=subprocess.STDOUT,timeout=565)
 assert p.returncode==0 and ('JOB '+k+' COMPLETED').lower() in (path/'check.log').read_text().lower(),k
 results.append(dict(job=k,source_sha256=hashlib.sha256(data).hexdigest(),sha256=hashlib.sha256(new).hexdigest(),seconds=time.monotonic()-start))
 with zipfile.ZipFile(w/(k+'.zip'),'w',zipfile.ZIP_DEFLATED,compresslevel=4) as z:
  for suffix in ['.inp','.dat']:z.write(path/(k+suffix),k+suffix)
  z.write(path/'check.log','check.log')
 (w/'receipt.json').write_text(json.dumps(results,indent=2))
