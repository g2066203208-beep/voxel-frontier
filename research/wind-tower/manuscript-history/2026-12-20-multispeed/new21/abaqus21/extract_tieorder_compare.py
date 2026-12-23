# Reproducible ODB audit for the isolated B100 Tie-order diagnostic.
# Run with Abaqus Python; source ODBs are opened read-only.
from odbAccess import openOdb
import os, json, math, hashlib
ROOT = r'D:\WT52\J112Mesh22'
CASES = {
    'coarse': (ROOT+r'\source\B100\run.odb', ROOT+r'\source\B100\run.inp'),
    'H2': (ROOT+r'\cases\B100_H2\J112B100H2.odb', ROOT+r'\cases\B100_H2\mesh.inp'),
    'TIEORDER': (ROOT+r'\cases\B100_TIEORDER_DIAG\J112B100TIEORDER_RUN.odb', ROOT+r'\cases\B100_TIEORDER_DIAG\mesh_tieorder_diag.inp'),
}
OUT = ROOT+r'\results\tieorder_diagnostic_20261222.json'

def sha(path):
    h=hashlib.sha256()
    f=open(path,'rb')
    try:
        while True:
            b=f.read(4*1024*1024)
            if not b: break
            h.update(b)
    finally: f.close()
    return h.hexdigest()

def run_one(tag, odb_path, inp_path):
    db=openOdb(odb_path,readOnly=True)
    out={'odb_path':odb_path,'inp_path':inp_path,'odb_sha256':sha(odb_path),'inp_sha256':sha(inp_path),'steps':{}}
    try:
        a=db.rootAssembly
        anchors=set()
        for name in a.nodeSets.keys():
            if name.startswith('FL_A'):
                for arr in a.nodeSets[name].nodes:
                    for n in arr:
                        if n.instanceName=='FLANGE_SOLID-1': anchors.add(int(n.label))
        flange=a.instances['FLANGE_SOLID-1']
        node_xyz=dict((int(n.label),tuple(float(x) for x in n.coordinates)) for n in flange.nodes)
        for step_name in ('PT_BALANCE','Gravity'):
            fr=db.steps[step_name].frames[-1]
            ps=[]
            for b in fr.fieldOutputs['PEEQ'].bulkDataBlocks:
                if not b.instance or b.instance.name!='FLANGE_SOLID-1': continue
                labs=b.elementLabels
                ip=getattr(b,'integrationPoints',None)
                for j,v in enumerate(b.data):
                    value=float(v[0] if hasattr(v,'__len__') else v)
                    ps.append((value,int(labs[j]),int(ip[j]) if ip is not None else 1))
            pmax=max(ps) if ps else (None,None,None)
            ts=[]
            for b in fr.fieldOutputs['S'].bulkDataBlocks:
                if not b.instance or b.instance.name!='PT_36X15P2-1': continue
                for j,v in enumerate(b.data):
                    ts.append((int(b.elementLabels[j]),float(v[0])))
            ts.sort()
            us={}
            for b in fr.fieldOutputs['U'].bulkDataBlocks:
                if b.instance and b.instance.name=='FLANGE_SOLID-1':
                    us.update((int(l),tuple(float(x) for x in v)) for l,v in zip(b.nodeLabels,b.data))
            av=[us[i] for i in anchors if i in us]
            out['steps'][step_name]={
                'time':float(fr.frameValue),
                'flange_PEEQ_max':pmax[0], 'flange_PEEQ_element':pmax[1], 'flange_PEEQ_ip':pmax[2],
                'flange_PEEQ_count_gt_1e-8':sum(v[0]>1e-8 for v in ps),
                'flange_PEEQ_count_gt_1':sum(v[0]>1.0 for v in ps),
                'tendon_element_count':len(ts),
                'tendon_stress_min_MPa':min(v for _,v in ts)/1e6,
                'tendon_stress_max_MPa':max(v for _,v in ts)/1e6,
                'tendon_force_sum_MN':sum(v for _,v in ts)*0.00112/1e6,
                'anchor_node_count_with_U':len(av),
                'anchor_U_max_abs_m':[max(abs(v[i]) for v in av) for i in range(3)],
                'anchor_U_max_vector_magnitude_m':max(math.sqrt(sum(x*x for x in v)) for v in av),
                'anchor_U_max_vector_node_label':max(((math.sqrt(sum(x*x for x in us[i])),i) for i in anchors if i in us))[1],
                'anchor_node_8400_U_m':us.get(8400),
                'anchor_node_8400_U_magnitude_m':math.sqrt(sum(x*x for x in us[8400])) if 8400 in us else None,
            }
        if tag=='TIEORDER':
            ns=a.nodeSets['WarnNodeMissMainIntersect'] if 'WarnNodeMissMainIntersect' in a.nodeSets.keys() else None
            if ns:
                warn=[n for arr in ns.nodes for n in arr]
                radii=[math.sqrt(float(n.coordinates[0])**2+float(n.coordinates[2])**2) for n in warn]
                out['tie_warning_nodes']={'count':len(warn),'instances':sorted(set(n.instanceName for n in warn)),
                    'y_min_m':min(float(n.coordinates[1]) for n in warn),'y_max_m':max(float(n.coordinates[1]) for n in warn),
                    'radius_min_m':min(radii),'radius_max_m':max(radii),
                    'r_lt_2p424_count':sum(r<2.424 for r in radii),
                    'r_2p424_to_2p484_count':sum(2.424<=r<=2.484 for r in radii),
                    'r_gt_2p484_count':sum(r>2.484 for r in radii)}
            els=[e for e in flange.elements if e.label==40124]
            if els:
                e=els[0]; xyz=[node_xyz[i] for i in e.connectivity]
                centroid=[sum(p[j] for p in xyz)/len(xyz) for j in range(3)]
                out['hotspot_element_geometry']={'element':e.label,'connectivity':list(e.connectivity),'centroid_m':centroid,
                    'centroid_radius_m':math.sqrt(centroid[0]**2+centroid[2]**2),
                    'anchor_node_8400_in_element':8400 in e.connectivity,
                    'anchor_node_8400_coordinates_m':node_xyz.get(8400)}
    finally:
        db.close()
    return out

report={tag:run_one(tag,*paths) for tag,paths in CASES.items()}
open(OUT,'w').write(json.dumps(report,indent=2,allow_nan=False)+'\n')
print(json.dumps(report,indent=2,allow_nan=False))



