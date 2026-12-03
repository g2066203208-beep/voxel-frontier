from abaqus import openMdb,session
from abaqusConstants import *
import os,re,json,hashlib
pairdir=r'D:/temp/TendonPair_EQ04'
basepath=r'D:/temp/BF8_EQ01_design/BF8_EQ01.cae'
template=r'C:/Users/REME/Documents/Codex/2026-11-30/l-m/work/v16/formal/ETM_EQ04/ETM_EQ04.inp'
source=open(template,'r').read()
blocks=re.split(r'(?m)^(?=\*[^*])',source)
ampblocks={bl.splitlines()[0].split('name=')[1].split(',')[0]:bl for bl in blocks if bl.lower().startswith('*amplitude,')}
assert len(ampblocks)==152
def build_pair(n):
 work=os.path.join(pairdir,'S%d'%n)
 if not os.path.isdir(work):os.mkdir(work)
 name='S%d_EQ04'%n
 db=openMdb(pathName=basepath)
 os.chdir(work)
 assert not os.path.exists(name+'.cae')
 db.saveAs(pathName=os.path.join(work,name+'.cae'))
 m=db.models['R57']
 for key,bl in ampblocks.items():
  values=[float(v) for line in bl.splitlines()[1:] if not line.startswith('*') for v in line.split(',') if v.strip()]
  m.amplitudes[key].setValues(data=tuple(zip(values[::2],values[1::2])))
 m.steps.changeKey(fromName='NTM_EQ01',toName='ETM_EQ04')
 m.steps['ETM_EQ04'].setValues(timePeriod=109.995)
 sec=m.sections['Section-32-SET_PT_ALL_GEOM']
 sec.setValues(area=.00014*n)
 kb=m.keywordBlock
 kb.synchVersions(storeNodesAndElements=False)
 def pos(prefix):return next(i for i,bl in enumerate(kb.sieBlocks) if bl.lower().startswith(prefix))
 stress=985950957.361661*8/n
 kb.replace(pos('*initial conditions, type=stress'),'*Initial Conditions, type=STRESS\nPT_36X15P2-1.SET_PT_ALL_ELEMS, %.9f, 0., 0.,'%stress)
 kb.replace(pos('*dynamic,'),'*Dynamic, application=TRANSIENT FIDELITY, IMPACT=NO\n0.005,109.995,1e-7,0.005')
 kb.insert(max(i for i,bl in enumerate(kb.sieBlocks) if bl.lower().startswith('*end step'))-1,'*Output, field, frequency=1\n*Contact Output\nCDISP')
 job=db.Job(name=name,model='R57',numCpus=4,numDomains=4,memory=70,memoryUnits=PERCENTAGE)
 job.writeInput(consistencyChecking=OFF)
 db.save()
 print((name,sec.area,stress,len(m.amplitudes),len(m.rootAssembly.instances)))
for count in [8,9,10]:build_pair(count)
