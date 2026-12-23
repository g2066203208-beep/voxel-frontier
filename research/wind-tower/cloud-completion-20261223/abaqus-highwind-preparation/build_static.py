"""Build two standalone 4-case static perturbation decks from the exact completed A100/IR120 parents.
No Abaqus invocation. Preserve all physical data and both initial equilibrium steps.
Read the actual wind load projection and actual ring coordinates; never invent node labels.
Python 3.11 + NumPy. All numerical units N, m, Pa.
"""
from pathlib import Path as P
import csv,json,re,hashlib,zipfile,math,sys
import numpy as np

PARENTS={
 'A100':dict(asset_id=913205841,zip_sha='4cfbd61e7c029df2d85efc1f0b421cb73fca0f76e3b755fdb075da28530bfa62',inp_sha='d861b30815e11ca2079ff58bede38cf8cac147ced540078c7c34f55fae6773fd',structure='1812290db2ce249e51da16947327e1c6ed89f8fd455f7641638aa886062b42f3'),
 'IR120':dict(asset_id=913206837,zip_sha='2a00d452a38850b5bebdab3e47761511dbbfa23572f7ebbd740b75500ffa25e4',inp_sha='1487db866106b62d027538055bc8961c110e8c447276d5a35e5eda4d4684a2c0',structure='20f223c95a3f1ca3d8086a81514171b4ad1b3398e6550ff6fb5a92edfc831ddb')
}
CLOAD_SHA='6e8f2d29fc646c18bc9b0a7e1b1b610a84e9c06292605f34b5bab3d9c2f7e111'
PARTS=['CSEG_%02d'%i for i in range(1,32)]+['FLANGE_SOLID']+['SSEG_%02d'%i for i in range(1,5)]
AXES=['FX','FY','FZ','MX','MY','MZ']
CASES=['S70_M_CONTROL','S70_F_CONTROL','S56_M_CONTROL','S56_F_CONTROL']
def sha(b):return hashlib.sha256(b).hexdigest()
def filesha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def norm(s):return sha('\n'.join(x.strip() for x in s.splitlines() if x.strip() and not x.startswith('**')).encode())
def readcsv(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def writecsv(p,rows):
    assert rows
    with p.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def dump(p,x):p.write_text(json.dumps(x,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf-8')
def maximum(x):return float(np.max(np.abs(x)))

def model_rings(model):
    # Exact algorithm of archived new21/validation/balance.py; additionally retain part/count/centroid.
    pts={}
    for part,txt in re.findall(r'(?ms)^\*Part, name=(\w+)\n(.*?)^\*End Part',model):
        if part not in PARTS:continue
        tr=re.search(r'(?ms)^\*Instance, name='+part+r'-1, part='+part+r'\n(.*?)^\*End Instance',model)[1]
        offset=np.fromstring(tr,sep=',') if tr.strip() else np.zeros(3)
        assert len(offset)==3
        xyz=np.fromstring(txt.split('*Node\n')[1].split('*')[0].replace(',',' '),sep=' ').reshape(-1,4)
        assert np.array_equal(xyz[:,0],np.arange(1,len(xyz)+1))
        for name,gen,lab in re.findall(r'(?m)^\*Nset, nset=(R46_\d+_[LU]), instance='+part+r'-1(, generate)?\n([^*]+)',model):
            ids=np.fromstring(lab.replace(',',' '),dtype=int,sep=' ')
            if gen:ids=np.arange(ids[0],ids[1]+1,ids[2])
            a=xyz[ids-1,1:]+offset
            assert len(set(ids))==len(a)==(24 if part.startswith('SSEG') else 48)
            assert np.ptp(a[:,1])<1e-5 and maximum(a[:,[0,2]].mean(0))<1e-5
            assert name not in pts
            pts[name]=(part,len(a),a.mean(0))
    assert len(pts)==72 and '*Nset, nset=SET_RNA_RP\n 1,' in model
    rp=np.fromstring(model.rsplit('*Node\n',1)[1].split('\n')[0],sep=',')
    assert np.array_equal(rp,[1,0,160,0])
    # Do not permit a local coordinate transform on the inherited global loading basis.
    assert not re.search(r'(?im)^\*Transform\s*,[^\n]*nset\s*=\s*(R46_|SET_RNA_RP)',model)
    return pts,rp[1:]

def read_parent(model,p):
    exp=PARENTS[model]
    assert filesha(p)==exp['zip_sha'],('parent archive mismatch',model)
    with zipfile.ZipFile(p) as z:
        assert z.testzip() is None
        names=[n for n in z.namelist() if n.lower().endswith('run.inp')]
        assert len(names)==1
        raw=z.read(names[0])
    assert sha(raw)==exp['inp_sha'],('parent inp mismatch',model)
    s=raw.decode('ascii').replace('\r','')
    assert s.count('*Step, name=E07, perturbation')==1
    prefix=s.split('*Step, name=E07, perturbation',1)[0]
    clean,n=re.subn(r'(?im)^\*Amplitude, name=(?:PE_[XZ]|CE_[XZ]|V(?:19|09)_[^,\n]+),[^\n]*\n[^*]+','',prefix)
    assert n==304 and clean.count('*Step,')==3 and clean.count('*Equation')==108
    no_check,m=re.subn(r'(?m)^\*Elset, elset=PLATE_CHECK.*\n[^*]+','',clean)
    assert m==1 and norm(no_check)==exp['structure'],('structural identity mismatch',model,norm(no_check))
    assert clean.count('*Step, name=MODAL_30')==1
    base=clean.split('*Step, name=MODAL_30',1)[0]
    steps=re.findall(r'(?im)^\*Step,\s*name=([^,\n]+)',base)
    assert steps==['PT_BALANCE','Gravity'] and base.count('*End Step')==2
    assert not re.search(r'(?im)^\*Include\b|^\*Base Motion\b|^\*Amplitude\b',base)
    # Mapping from the actual already-used W19 step, not a guessed sign convention.
    step=s.split('*Step, name=W19, perturbation',1)[1].split('*End Step',1)[0]
    c=re.findall(r'(?m)^\*Cload, op=NEW, amplitude=V19_(\w+)\n([^*]+)',step)
    assert len(c)==150 and len({a for a,b in c})==150
    assert norm('\n'.join(a+'\n'+b for a,b in c))==CLOAD_SHA
    loads={}
    for channel,txt in c:
        nset,dof,w=[x.strip() for x in txt.strip().split(',')]
        loads[channel]=(nset,int(dof),float(w))
    assert len(set((a,b) for a,b,c in loads.values()))==150
    pts,rp=model_rings(base)
    return base,loads,pts,rp,dict(parent=exp,initial_steps=steps,removed_amplitudes=n,removed_modal_step=True,structure_before_modal_removal=norm(no_check),base_sha256=sha(base.encode('ascii')),cloads_digest=CLOAD_SHA)

def load_sources(root):
    allrows=readcsv(root/'steady_56_70_150ch.csv')
    sel=readcsv(root/'selected_static_loads_600rows.csv')
    rec=json.loads((root/'receipt.json').read_text())
    ref=readcsv(root/'all_56_recomputed_actions.csv')
    geom=readcsv(root/'geometry.csv')
    assert len(allrows)==8400 and len(sel)==600 and len(ref)==56
    groups={}
    for r in allrows:
        k=tuple(float(r[x]) for x in ['speed_mps','yaw_deg','azimuth_deg'])
        values=groups.setdefault(k,{})
        assert r['channel'] not in values
        values[r['channel']]=float(r['value_N_or_Nm'])
    assert len(groups)==56 and all(len(v)==150 and all(math.isfinite(x) for x in v.values()) for v in groups.values())
    assert sum(k[0]==70 for k in groups)==20 and sum(k[0]==56 for k in groups)==36
    reference={tuple(float(x) for x in row['key'].split('/')):row for row in ref}
    assert set(reference)==set(groups)
    selected={}
    for row in sel:
        k=tuple(float(row[x]) for x in ['speed_mps','yaw_deg','azimuth_deg'])
        v=float(row['value_N_or_Nm']);ch=row['channel']
        assert groups[k][ch]==v
        selected.setdefault(row['case_id'],{})[ch]=v
    assert list(selected)==CASES and all(len(v)==150 for v in selected.values())
    poses={x['case_id']:(int(x['speed']),int(x['yaw']),int(x['azimuth'])) for x in rec['order']}
    assert list(poses)==CASES and all(selected[c]==groups[k] for c,k in poses.items())
    bounds={}
    for row in geom:
        bounds.setdefault(row['part'],[]).append(float(row['z_m']))
    assert list(bounds)==PARTS
    return groups,reference,selected,poses,bounds

def mapping_and_balance(model,loads,pts,rp,groups,reference,bounds):
    maps=[];coords={};weights={}
    for j,part in enumerate(PARTS,1):
        for side,h in [('L',min(bounds[part])),('U',max(bounds[part]))]:
            n='R46_%02d_%s'%(j,side);p,num,pos=pts[n]
            assert p==part and abs(pos[1]-h)<1e-5
            for suffix,dof,sign in [('D1',3,1),('D3',1,-1)]:
                ch=n+'_'+suffix;a,b,c=loads[ch]
                assert a==n and b==dof and abs(num*c-sign)<1.61e-6
                coords[ch]=pos;weights[ch]=num*c
                maps.append(dict(model=model,channel=ch,target=n,dof=dof,per_node_multiplier=c,node_count=num,centroid_X_m=pos[0],centroid_Y_m=pos[1],centroid_Z_m=pos[2],resultant_multiplier=num*c,part=part,nominal_y_m=h))
    for j,k in enumerate(AXES,1):
        ch='R55_RNA_'+k;assert loads[ch]==('SET_RNA_RP',j,1.)
        coords[ch]=rp;weights[ch]=1.
        maps.append(dict(model=model,channel=ch,target='SET_RNA_RP',dof=j,per_node_multiplier=1.,node_count=1,centroid_X_m=rp[0],centroid_Y_m=rp[1],centroid_Z_m=rp[2],resultant_multiplier=1.,part='RNA_RP',nominal_y_m=160.))
    assert set(coords)==set(loads) and len(maps)==150
    audit=[]
    for key,vals in groups.items():
        assert set(vals)==set(loads)
        Fb=np.zeros(3);Mb=Fb.copy();Fj=Fb.copy();Mj=Fb.copy()
        for ch,v in vals.items():
            a,dof,c=loads[ch];q=np.zeros(3)
            if dof<=3:
                q[dof-1]=v*weights[ch]
                Fb+=q;Mb+=np.cross(coords[ch],q)
                if ch.startswith('R55_') or int(ch.split('_')[1])>=32:
                    Fj+=q;Mj+=np.cross(coords[ch]-np.array([0,112,0]),q)
            else:
                q[dof-4]=v;Mb+=q;Mj+=q
        row=reference[key]
        jf=np.array([float(row[x]) for x in AXES[:3]]);jm=np.array([float(row[x]) for x in AXES[3:]])
        ef=maximum(Fj-jf);em=maximum(Mj-jm)
        bfh=float(np.hypot(Fb[0],Fb[2]));bmh=float(np.hypot(Mb[0],Mb[2]))
        bfr=abs(bfh-float(row['base_F_horizontal']));bmr=abs(bmh-float(row['base_M_horizontal']))
        err=max(ef/max(1.,maximum(jf)),em/max(1.,maximum(jm)),bfr/max(1.,float(row['base_F_horizontal'])),bmr/max(1.,float(row['base_M_horizontal'])))
        assert err<4e-6,(model,key,err)
        audit.append(dict(model=model,speed_mps=key[0],yaw_deg=key[1],azimuth_deg=key[2],base_FX_N=Fb[0],base_FY_N=Fb[1],base_FZ_N=Fb[2],base_MX_Nm=Mb[0],base_MY_Nm=Mb[1],base_MZ_Nm=Mb[2],base_Fh_N=bfh,base_Mh_Nm=bmh,joint_FX_N=Fj[0],joint_FY_N=Fj[1],joint_FZ_N=Fj[2],joint_MX_Nm=Mj[0],joint_MY_Nm=Mj[1],joint_MZ_Nm=Mj[2],joint_F_residual_N=ef,joint_M_residual_Nm=em,base_Fh_residual_N=bfr,base_Mh_residual_Nm=bmr,max_normalized_residual=err))
    return maps,audit

def output_requests():
    return '*Restart, write, frequency=0\n*Output, field, op=NEW, frequency=1\n*Node Output\nU,RF\n*Element Output, position=INTEGRATION POINTS\nS\n'
def static_step(name,loads,values):
    assert set(loads)==set(values)
    # Perturbation load increments only; one CLOAD block, no dynamic amplitude or gravity reload.
    body='*Step, name='+name+', perturbation\nSteady parked wind load increment about the same Gravity state.\n*Static\n*Cload\n'
    for ch,(n,d,c) in loads.items():
        body+='%s, %d, %.16e\n'%(n,d,c*values[ch])
    body+=output_requests()+'*End Step\n'
    parsed=re.findall(r'(?m)^\*Cload\n([^*]+)',body)
    assert len(parsed)==1
    rows=[tuple(x.strip() for x in l.split(',')) for l in parsed[0].strip().splitlines()]
    got={(n,int(d)):float(v) for n,d,v in rows}
    assert len(rows)==len(got)==150
    assert all(abs(got[n,d]-c*values[ch])<=max(1e-10,abs(c*values[ch])*1e-15) for ch,(n,d,c) in loads.items())
    return body,got

def main(inputs,parents,out):
    out.mkdir(parents=True,exist_ok=False)
    groups,refs,selected,poses,bounds=load_sources(inputs)
    maps=[];audits=[];manifest=[];allchecks=[]
    for model in PARENTS:
        base,loads,pts,rp,receipt=read_parent(model,parents/(model+'.zip'))
        m,a=mapping_and_balance(model,loads,pts,rp,groups,refs,bounds);maps+=m;audits+=a
        # Original Gravity output is preserved. Explicitly request complete static base U/RF/S
        # at last increment using a high frequency; last increment is always output in Standard.
        # OP=ADD retains all original base output, including the material diagnostics.
        k=base.rfind('*End Step')
        assert k>=0
        trailing=base[k+len('*End Step'):]
        assert all(not l.strip() or l.lstrip().startswith('**') for l in trailing.splitlines()), repr(trailing[:500])
        addition='** Added full-field base-state output only; no change of physics.\n*Output, field, op=ADD, frequency=1000000\n*Node Output\nU,RF\n*Element Output, position=INTEGRATION POINTS\nS\n'
        base_output=base[:k]+addition+base[k:]
        assert base_output.replace(addition,'',1)==base
        deck=base_output
        for cid in CASES:
            st,got=static_step(cid,loads,selected[cid]);deck+=st
            for ch,(n,d,c) in loads.items():
                allchecks.append(dict(model=model,case_id=cid,channel=ch,target=n,dof=d,source_value_N_or_Nm=selected[cid][ch],projected_per_node_N_or_Nm=c*selected[cid][ch],written_value_N_or_Nm=got[n,d]))
        assert deck.count('*Step,')==6 and deck.count('*End Step')==6 and deck.count('*Equation')==108
        assert not re.search(r'(?im)^\*Include\b|^\*Base Motion\b|^\*Modal Dynamic\b|^\*Frequency\b|^\*Amplitude\b',deck)
        tail=deck[len(base_output):]
        assert tail.count('*Cload\n')==4 and tail.count('*Static\n')==4 and tail.count(', perturbation\n')==4
        b=deck.encode('ascii');name=model+'_EWM_STATIC.inp';(out/name).write_bytes(b)
        assert (out/name).read_bytes()==b
        receipt.update(model=model,file=name,sha256=sha(b),bytes=len(b),cases=CASES,nsteps=6,static_steps=4,cload_rows=600,base_output_only_added=True,solver_invoked=False,datacheck_passed=False)
        manifest.append(receipt)
    assert len(maps)==300 and len(audits)==112 and len(allchecks)==1200
    # Cross-configuration load definitions and their actual written values must match exactly.
    assert [{k:v for k,v in r.items() if k!='model'} for r in allchecks[:600]]==[{k:v for k,v in r.items() if k!='model'} for r in allchecks[600:]]
    writecsv(out/'channel_mapping.csv',maps);writecsv(out/'all_56_poses_actual_deck_projection.csv',audits);writecsv(out/'control_load_readback.csv',allchecks)
    for n in ['steady_56_70_150ch.csv','selected_static_loads_600rows.csv','all_56_recomputed_actions.csv','receipt.json','geometry.csv']:
        (out/n).write_bytes((inputs/n).read_bytes())
    dump(out/'preflight.json',dict(state='BUILT_AND_TEXT_AUDITED_NOT_DATACHECKED',solver_invoked=False,datacheck_passed=False,parents=manifest,actual_pose_projection_checks=len(audits),actual_control_cload_readbacks=len(allchecks),max_relative_projection_residual=max(r['max_normalized_residual'] for r in audits),source_hashes={n:filesha(inputs/n) for n in ['steady_56_70_150ch.csv','selected_static_loads_600rows.csv','all_56_recomputed_actions.csv','receipt.json','geometry.csv']},limits=['4 steady external load control poses, not continuous critical search or turbulent wind response','Fixed original RNA geometry with external loads moved to original RP; no geometric yaw/azimuth reassembly','Linear perturbation: no new plasticity, damage, contact opening or ultimate strength result','Abaqus/Standard native Data Check and solution only on licensed local machine; no new modal extraction','Base outputs added only; all original physical input and PT_BALANCE/Gravity preserved']))
    print(json.dumps(json.loads((out/'preflight.json').read_text()),indent=2),flush=True)
if __name__=='__main__':main(*map(P,sys.argv[1:4]))
