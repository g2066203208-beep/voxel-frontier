"""R4/IR120. Build new perturbation steps with independent zero IC and real archive loads."""
from pathlib import Path as P
import re,zipfile,hashlib,sys,json,os
import numpy as np
def sha(b):return hashlib.sha256(b).hexdigest()
def norm(s):return sha('\n'.join(l.strip() for l in s.splitlines() if l.strip() and not l.startswith('**')).encode())
def part(s,n):return re.search(r'(?ms)^\*Part, name='+n+r'\n.*?^\*End Part',s)[0]
def plate(s):return re.search(r'(?ms)^\*Material, name=Q355_(?:FLANGE|AR).*?(?=^\*Material, name=Q355_TOWER)',s)[0]
def amps(tag,times,vals):
    assert len(vals)==len(times) and np.isfinite(vals).all() and np.all(np.diff(times)>0) and times[0]==0
    return '*Amplitude, name='+tag+', time=STEP TIME\n'+''.join('%.3f,%.14e\n'%(t,v) for t,v in zip(times,vals))
def main(folder,thickness,base,group):
    folder.mkdir(exist_ok=False,parents=True)
    site=P(__file__).resolve().parents[1]
    pt=base/'pt52'
    b=(pt/'K05/run.inp').read_bytes()
    assert sha(b)=='63d63135215bcc8bb46e1b7ce3c624b1a93aeccf95bbbeb552aa27bae0f87cf6'
    s=b.decode().replace('\r','').rsplit('*Step,',1)[0]
    s,N=re.subn(r'(?im)^\*Amplitude, name=EQ05_[XZ],.*\n[^*]+','',s)
    assert N==2 and s.count('*Step,')==3
    archive=base/'quake/higher-seismic-candidate-INPs.zip'
    assert sha(archive.read_bytes())=='506359994e97fa3615a6e7d6883396d136fc3076f6a68314f6be4f9c2051a6a6'
    with zipfile.ZipFile(archive) as ar:
        ref=ar.read('K2_CAP3/R57_K2_CAP3_NTM_EQ04.inp').decode('utf8').replace('\r','')
    c=re.findall(r'(?im)^\*Cload, op=NEW, amplitude=(.+)\n([^*]+)',ref)
    assert len(c)==150 and len(set(r[0] for r in c))==150
    cd=norm('\n'.join(x+'\n'+y for x,y in c))
    assert cd=='6e8f2d29fc646c18bc9b0a7e1b1b610a84e9c06292605f34b5bab3d9c2f7e111'
    def rings(q):return re.findall(r'(?im)^\*Nset, nset=R46_.*\n[^*]+',q)
    assert rings(s)==rings(ref) and len(rings(s))==72
    p=(pt/'native/B120/probe.inp').read_bytes()
    assert sha(p)=='7369c839aaca556018afa3b206e9af87aeab349fd13432d3b30d4cb24be7ae10'
    y=p.decode().replace('\r','')
    improved=s
    for name in ['FLANGE_SOLID','PT_36X15P2']: improved=improved.replace(part(s,name),part(y,name))
    improved=improved.replace(plate(s),plate(y))
    refwind=''.join(re.findall(r'(?im)^\*Amplitude, name=R(?:46|55)_.*\n[^*]+',ref))
    ir_digest=norm(improved.replace('*Material, name=C65',refwind+'*Material, name=C65',1))
    assert ir_digest=='04e8323c79bd6cf07f8f1d8a75bc0d464d6f338e27514f9395032eba7c26ea39',ir_digest
    assert thickness in (100,120)
    if thickness==120:s=improved
    assert 'Q420' not in s and s.count('*Equation')==108
    header=dict(K05=sha(b),IR120geometry=sha(p),thickness_mm=thickness,structure=norm(s),old_ir120_with_wind_digest=ir_digest,cloads=cd,dt_s=.005,field_dt_s=1.,local_history_dt_s=.05,wind={},cases=[])
    # 100 and 120 mm models have identical labels. Probe all eight points of six flange elements.
    s=s.replace('*End Assembly','*Elset, elset=PLATE_CHECK, instance=FLANGE_SOLID-1\n4849,4992,6082,6114,6546,6756\n*End Assembly')
    quake=site/'seismic/I7R_EQ07.csv'
    data=np.loadtxt(quake,delimiter=',',skiprows=1)
    eqtime=data[:,0]
    assert data.shape==(49800,3) and np.max(abs(eqtime-np.arange(49800)*.005))<1.e-10
    assert np.allclose(np.max(abs(data[:,1:]),axis=0),[.97981334,.91487531],atol=1e-7)
    header.update(quake=sha(quake.read_bytes()),record='I7R_EQ07',earthquake_length_s=eqtime[-1])
    et=eqtime[-1]
    dur=round(et+30.,3)
    blocks=[]
    for j,axis in enumerate('XZ'):
        acc=data[:,j+1]
        if group=='A':blocks.append(amps('PE_'+axis,eqtime,acc))
        blocks.append(amps('CE_'+axis,np.r_[0.,29.995,eqtime+30.],np.r_[0.,0.,acc]))
    cases=[('E07',None,'PE',et)] if group=='A' else []
    speeds={'A':['19.20214','9.343881'],'B':['15','24']}[group]
    for speed in speeds:
        lab='V%02d'%int(float(speed))
        source=base/('Pair20261220/bf8/full/npz' if group=='A' else 'Wind21')/('native-full-'+speed+'-NTM.npz')
        sig=sha(source.read_bytes())
        if group=='A':assert sig=={'9.343881':'14986b90a17487342ce274ecd0c26c3f69aa6e9dbeee9570422df3688f417653','19.20214':'2b7f7770622c01bd0537b22ee790f590927f0e666f324659a0985bc91f44a544'}[speed]
        with np.load(source,allow_pickle=False) as f:
            t=f['time_s'];names=[str(x)for x in f['names']];vals=f['values']
            assert np.max(abs(t-np.arange(12000)*.05))<1.e-9 and vals.shape==(150,12000) and set(names)=={x for x,_ in c}
            assert abs(float(f['speed_mps'])-float(speed))<1e-7 and str(f['turbulence'])=='NTM'
        count=np.searchsorted(t,dur)+1
        assert t[count-1]>=dur and np.allclose(vals[:,0],0)
        header['wind'][lab]=dict(source=source.name,sha256=sig,points=int(count),until=t[count-1],speed=float(speed))
        for nm,vec in zip(names,vals):blocks.append(amps(lab+'_'+nm,t[:count],vec[:count]))
        cases+=[('W'+lab[1:],lab,None,dur),('C'+lab[1:],lab,'CE',dur)]
    s=s.replace('*Step, name=PT_BALANCE',''.join(blocks)+'*Step, name=PT_BALANCE',1)
    for name,wind,eq,duration in cases:
        header['cases'].append(dict(name=name,wind=wind,eq=eq,duration=duration))
        s+='*Step, name='+name+', perturbation\nIndependent transient from gravity state.\n*Modal Dynamic, CONTINUE=NO\n0.005,%.3f\n'%duration
        if wind:s+=''.join('*Cload, op=NEW, amplitude='+wind+'_'+nm+'\n'+ln.strip()+'\n' for nm,ln in c)
        if eq:s+='*Base Motion, dof=1, type=ACCELERATION, amplitude='+eq+'_X\n*Base Motion, dof=3, type=ACCELERATION, amplitude='+eq+'_Z\n'
        s+='''*Restart, write, frequency=0
*Output, field, op=NEW, frequency=200
*Node Output, nset=SET_RNA_RP
U,V,A
*Element Output, elset=CSEG_31-1.SET_ALL
S
*Element Output, elset=SSEG_01-1.SET_ALL
S
*Element Output, elset=FLANGE_SOLID-1.SET_ALL
S
*Element Output, elset=PT_36x15p2-1.SET_PT_ALL_ELEMS
S
*Output, history, op=NEW, frequency=1
*Node Output, nset=SET_RNA_RP
U1,U3,A1,A3
*Output, history, frequency=10
*Element Output, elset=PLATE_CHECK
S11,S22,S33,S12,S13,S23
*End Step
'''
    deck=s.encode('ascii')
    header['sha256']=sha(deck)
    (folder/'run.inp').write_bytes(deck)
    (folder/'model.json').write_text(json.dumps(header,indent=2),encoding='utf8')
    print(folder.name,header['sha256'],len(deck),[c[0] for c in cases],flush=True)
if __name__=='__main__':main(P(sys.argv[1]),int(sys.argv[2]),P(sys.argv[3]),sys.argv[4])
