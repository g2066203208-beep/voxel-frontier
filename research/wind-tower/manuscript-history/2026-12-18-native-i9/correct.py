from audit import *
import zipfile,numpy as np
z=zipfile.ZipFile('strong.zip');e=files['E'].read_text();assert sha(files['E'])=='2a18029a328ae9201c1a8daa3868558fb2d1bcdecb4a76e25e316198bee1064a'
old=(o/'baseline_source/R57_EQ04.inp').read_text();assert sha(o/'baseline_source/R57_EQ04.inp')=='c51650b7ba732546e45d0152399954793ea7962b6b29a08b9edcde844eb1eef5'
def pre(s):return clean(s.split('*Amplitude,')[0])+clean(s[s.index('*Step, name=PT_BALANCE'):s.index('*Step, name=MODAL_30')])
for k in ('03','05'):
 raw=z.read('K4_CAP5/R57_K4_CAP5_EQ'+k+'.inp');s=raw.decode().replace('\r','');h=hashlib.sha256(raw).hexdigest();assert h==next(x['new_inp_sha256'] for x in json.load(open('seis.json'))['records'] if x['case']=='EQ'+k and x['scenario']=='K4_CAP5');print(k,'shared CDP preload',pre(s)==pre(old));
 if pre(s)!=pre(old):print(list(difflib.unified_diff(pre(old),pre(s),n=0))[:9])
 d=P('K'+k);d.mkdir(exist_ok=True);am=[];pk=[]
 for name,axis in [('EQ_X_EAST_SI','X'),('EQ_Z_MINUS_NORTH_SI','Z')]:
  a=s.split('*Amplitude, name='+name+', time=STEP TIME\n')[1].split('*')[0];v=np.fromstring(a.replace(',',' '),sep=' ').reshape(-1,2);end=v[-1,0];assert np.max(abs(np.diff(v[:,0])-.005))<1e-8 and v[0,0]==0
  am.append('*Amplitude, name=EQ'+k+'_'+axis+', time=STEP TIME\n'+a.strip()+'\n');pk.append(float(abs(v[:,1]).max()))
 assert ('0.005,%g,1e-7,0.005'%end) in s
 y=re.sub(r'(?im)^\*Amplitude,.*\n[^*]*',lambda m:(''.join(am) if 'name=EQ04_X,' in m[0] else ''),e).replace('EQ04','EQ'+k).replace('0.005,79.995','0.005,%g'%end);assert y.count('*Base Motion')==2 and '*Cload' not in y
 assert clean(y[y.index('*Material,'):y.index('*Initial Conditions, type=STRESS')])==clean(e[e.index('*Material,'):e.index('*Initial Conditions, type=STRESS')]) and '1.28e+09' in y and y.count('*Amplitude,')==2
 f=d/'run.inp';assert not f.exists();f.write_bytes(y.encode());meta=dict(input_sha256=sha(f),source=h,duration=end,dt=.005,spectrum='K4_CAP5',CDP_preload_identical=pre(s)==pre(old),PGA_XZ_ms2=pk,transfer='R4 100mm prestressed modal; positive base accelerations for equivalent negative unit inertia forces; remove unused wind tables');(d/'source.json').write_text(json.dumps(meta,indent=2));print(meta)
