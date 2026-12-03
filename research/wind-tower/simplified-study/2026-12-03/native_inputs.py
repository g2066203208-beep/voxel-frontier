from pathlib import Path
import sys,re,zipfile,json,hashlib,io
import numpy as np
o=Path(__file__).resolve().parent; native=o/'native';native.mkdir(exist_ok=True)
base=Path(sys.argv[2]).read_bytes().replace(b'\r\n',b'\n');assert b'985950957.361661' in base
def parse(data):
 ret={}
 for m in re.finditer(rb'^\*Amplitude, name=([^,\r\n]+)[^\n]*\n([^*]+)',data,re.M|re.I):
  ret[m[1]]=np.fromstring(b','.join(l.strip().rstrip(b',') for l in m[2].strip().splitlines()),sep=',').reshape(-1,2)
 return ret
with zipfile.ZipFile(sys.argv[1]) as z:
 rec=next(r for r in json.loads(z.read('R55_receipt.json'))['cases'] if r['case']=='1ETM')
 with zipfile.ZipFile(io.BytesIO(z.read(rec['archive']))) as f:raw=f.read('wind_amplitudes.inc')
 assert hashlib.sha256(raw).hexdigest()==rec['files']['wind_amplitudes.inc'];wind=parse(raw)
 for e in ['EQ04','EQ05']:
  r=next(r for r in json.loads(z.read('R45_receipt.json'))['records'] if r['id']==e);eq=z.read(e+'_'+r['station']+'_amplitudes.inc');assert hashlib.sha256(eq).hexdigest()==r['amplitude_sha256'];q=parse(eq);end=30+next(iter(q.values()))[-1,0];amps={}
  for k,v in wind.items():
   last=np.searchsorted(v[:,0],end);amps[k]=v[:last+1]
  for k,v in q.items():
   v[:,0]+=30;amps[k]=np.vstack(([[0,0],[29.995,0]],v))
  def sub(m):
   a=amps[m[1]];lines=io.StringIO();np.savetxt(lines,a,fmt='%.15g',delimiter=',');return b'*Amplitude, name='+m[1]+b'\n'+lines.getvalue().encode()
  pat=rb'^\*Amplitude, name=([^,\r\n]+)[^\n]*\n(?:[^*\n][^\n]*\n)+'
  deck,n=re.subn(pat,sub,base,flags=re.M|re.I);assert n==152
  deck=deck.replace(b'0.005,229.995,1e-7,0.005',('0.005,%.3f,1e-7,0.005'%end).encode()).replace(b'NTM_EQ01',('ETM_'+e).encode())
  for k,v in parse(deck).items():assert np.allclose(v,amps[k],rtol=1e-12,atol=1e-12)
  n='BF8_ETM_'+e;(native/(n+'.inp')).write_bytes(deck)
