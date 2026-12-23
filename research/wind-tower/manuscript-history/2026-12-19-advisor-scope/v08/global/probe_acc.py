"""Run from the output folder with abaqus python probe_acc.py <WEC_directory> [K05_dir]. No solve."""
from pathlib import Path as P
import numpy as np
from odbAccess import openOdb
import sys,json,hashlib
base=P(sys.argv[1])
files={t:base/t/'run.odb' for t in 'WEC'}
if len(sys.argv)>2:files['K05']=P(sys.argv[2])/'run.odb'
results={}
for tag,f in files.items():
    db=openOdb(path=str(f.resolve()),readOnly=True)
    st=db.steps[list(db.steps.keys())[-1]]
    reg={};all_hist=set()
    for name in st.historyRegions.keys():
        d=st.historyRegions[name].historyOutputs
        all_hist.update(d.keys())
        if any(k.startswith(('A1','A3','TA1','TA3','GA','GAA','V1','V3')) for k in d.keys()):
            obj=dict(keys=sorted(d.keys()))
            if name.startswith('Node '):
                part,lab=name[5:].split('.')
                if part in db.rootAssembly.instances.keys():
                    obj['coord_m']=list(map(float,db.rootAssembly.instances[part].getNodeFromLabel(int(lab)).coordinates))
            for key in ['A1','A2','A3','TA1','TA3','V1','V3']:
                if key in d.keys():
                    x=np.asarray(d[key].data);obj[key]={'count':len(x),'abs_peak':float(np.max(np.abs(x[:,1])))}
            reg[name]=obj
    fields={};total=0
    for i,fr in enumerate(st.frames):
        for k in fr.fieldOutputs.keys():
            if k not in ('A','TA','GA','GAA','V','UT','U'):continue
            if k not in fields:fields[k]={}
            if k=='U' and i>0:continue
            vals=fr.fieldOutputs[k]
            key=repr([(b.instance.name if b.instance else 'ROOT',len(b.data)) for b in vals.bulkDataBlocks]) if k!='U' else str(len(vals.values))
            fields[k][key]=fields[k].get(key,0)+1
    results[tag]=dict(step=st.name,frames=len(st.frames),all_history_keys=sorted(all_hist),recorded=reg,fields=fields,odb_sha256=hashlib.sha256(f.read_bytes()).hexdigest())
    print(tag,len(reg),len(st.frames),list(reg)[:6],flush=True)
    db.close()
    P("accel_inventory.json").write_text(json.dumps(results,indent=2))
