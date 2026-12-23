# -*- coding: utf-8 -*-
# Compatible with the Python shipped with Abaqus (2.7 or 3.x).
from __future__ import print_function
import os, sys, re, zipfile, hashlib, json, math
PARENT='1487db866106b62d027538055bc8961c110e8c447276d5a35e5eda4d4684a2c0'
ZIP='4cfbd61e7c029df2d85efc1f0b421cb73fca0f76e3b755fdb075da28530bfa62'
HASH={'X':'60bc61db076d4fc2fe9d97ab43894e2e98e952af6325633dc02fb335d7424686','Z':'28529e9bbaeb9390e6b1f7439e840b41e4a256a57557154dc8af5f901b0eeff8'}
STEP='E_TCU068_I7R'
def sha(b): return hashlib.sha256(b).hexdigest()
def require(x,msg):
    if not x: raise RuntimeError(msg)
def read(p):
    with open(p,'rb') as f:return f.read()
def textwrite(p,t):
    with open(p,'wb') as f:f.write(t.encode('ascii'))
def prepare(parent,motion,out):
    raw=read(parent)
    if parent.lower().endswith('.zip'):
        require(sha(raw)==ZIP,'Wrong original IR120 zip SHA256. Stop; do not substitute a different model.')
        with zipfile.ZipFile(parent) as z:
            hits=[n for n in z.namelist() if n.lower().endswith('run.inp')]
            require(len(hits)==1,'Original ZIP must contain exactly one run.inp')
            raw=z.read(hits[0])
    require(sha(raw)==PARENT,'Wrong original IR120 run.inp SHA256')
    s=raw.decode('ascii').replace('\r','')
    prefix,tail=s.split('*Step, name=E07, perturbation',1)
    e07,rest=tail.split('*End Step',1)
    require('*Modal Dynamic, CONTINUE=NO' in e07 and '*Cload' not in e07,'Original E07 is not the expected pure earthquake step')
    require(re.search(r'(?m)^0\.005,248\.995$',e07),'Unexpected E07 duration')
    for a,dof in [('X',1),('Z',3)]:require('*Base Motion, dof=%s, type=ACCELERATION, amplitude=PE_%s'%(dof,a) in e07,'Original base motion missing')
    clean,count=re.subn(r'(?im)^\*Amplitude, name=(?:PE_[XZ]|CE_[XZ]|V(?:19|09)_[^,\n]+),[^\n]*\n[^*]+','',prefix)
    require(count==304 and clean.count('*Step,')==3 and clean.count('*Equation')==108,'Original structure/amplitude signature mismatch')
    amps=''; data={}; pga={}
    for axis in ('X','Z'):
        b=read(os.path.join(motion,'TCU068_'+axis+'.inc'))
        require(sha(b)==HASH[axis],'Waveform SHA256 mismatch '+axis)
        t=b.decode('ascii').replace('\r',''); lines=t.splitlines()
        require(lines[0]=='*Amplitude, name=TCU068_'+axis+', time=STEP TIME','Wrong amplitude header')
        v=[tuple(map(float,l.split(','))) for l in lines[1:] if l.strip()]
        require(len(v)==19000 and all(len(x)==2 and abs(x[0]-i*.005)<1e-8 and not (math.isnan(x[1]) or math.isinf(x[1])) for i,x in enumerate(v)),'Bad motion samples')
        data[axis]=v;pga[axis]=max(abs(x[1]) for x in v);amps+=t.rstrip()+'\n'
    require(abs(pga['X']-4.698736334672215)<1e-10 and abs(pga['Z']-3.3330107890758036)<1e-10,'PGA mismatch')
    marker='*Step, name=PT_BALANCE'
    require(clean.count(marker)==1,'Missing initial-state step')
    made=clean.replace(marker,amps+marker,1)
    require(made.replace(amps,'',1)==clean,'Unexpected model change')
    step=e07.replace('0.005,248.995','0.005,94.995').replace('amplitude=PE_X','amplitude=TCU068_X').replace('amplitude=PE_Z','amplitude=TCU068_Z')
    # Add output requests only for the previously existing distributed-load ring sets, if found.
    # No new mesh, physical boundary or material card is introduced.
    assembly=clean.split('*End Assembly',1)[0]
    names=re.findall(r'(?im)^\*Nset,\s*nset\s*=\s*([^,\r\n]+)',assembly)
    rings=sorted(set(n.strip() for n in names if re.match(r'(?i)^R46_\d+_U(?:_|$)',n.strip())))
    # Prefer exact endpoint names, or skip rather than guess labels.
    rings=[n for n in rings if re.match(r'(?i)^R46_\d+_U$',n)]
    if len(rings)==36:
        at=step.lower().find('*output, history')
        require(at>=0,'History marker missing')
        step=step[:at]+''.join('*Node Output, nset='+n+'\nU,A\n' for n in rings)+step[at:]
    else:rings=[]
    require(len(rings)==36,'Missing ring sets')
    step=step.replace('frequency=200','frequency=10').replace('*Output, history, frequency=10','*Output, history, frequency=1')
    deck=made+'*Step, name='+STEP+', perturbation'+step+'*End Step\n'
    require(deck.count('*Step,')==4 and deck.count('*Modal Dynamic')==1 and deck.count('*Base Motion')==2 and deck.count('*Equation')==108,'Unexpected generated step signature')
    require('*Cload' not in step and '*Include' not in deck and 'amplitude=PE_' not in deck and 'amplitude=CE_' not in deck,'Unexpected load/include')
    textwrite(os.path.join(out,'IR120_I7R.inp'),deck)
    csv='t_s,A_X_mps2,A_Z_mps2\n'+''.join('%.3f,%.16e,%.16e\n'%(x[0],x[1],z[1]) for x,z in zip(data['X'],data['Z']))
    textwrite(os.path.join(out,'base_motion_mps2.csv'),csv)
    rec=dict(status='PREPARED, NOT SOLVED',parent_sha256=PARENT,deck_sha256=sha(deck.encode('ascii')),unchanged_initial_structure_sha256=sha(clean.encode('ascii')),scale=.9228498855303817,step=STEP,dt_s=.005,npts=19000,duration_s=94.995,PGA_mps2=pga,source_wave_sha256=HASH,removed_old_amplitudes=count,ring_output_sets=rings,scope='One pure earthquake; original initial state and modal damping retained. No new wind or mesh change. Ring outputs only if archived names recognized.')
    textwrite(os.path.join(out,'preflight.json'),json.dumps(rec,indent=2)+'\n')
    print(json.dumps(rec,indent=2))
if __name__=='__main__':prepare(sys.argv[1],sys.argv[2],sys.argv[3])

