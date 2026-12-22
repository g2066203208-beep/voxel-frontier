# Audit the 36 four-node strand-to-flange equations and their realized ODB kinematics.
from odbAccess import openOdb
import os, re, json, math
ROOT=os.environ.get('J112_ROOT',r'D:\WT52\J112Mesh22')
PAIRS={
 'coarse':(ROOT+r'\source\B100\run.odb',ROOT+r'\source\B100\run.inp'),
 'H2':(ROOT+r'\cases\B100_H2\J112B100H2.odb',ROOT+r'\cases\B100_H2\mesh.inp'),
 'TIEORDER':(ROOT+r'\cases\B100_TIEORDER_DIAG\J112B100TIEORDER_RUN.odb',ROOT+r'\cases\B100_TIEORDER_DIAG\mesh_tieorder_diag.inp')}
OUT=ROOT+r'\results\anchor_equation_audit_20261222.json'

def parse_equations(path):
    text=open(path,'r').read()
    raw=re.findall(r'(?im)^\*Equation\s*\n\s*5\s*\n((?:[^*\n][^\n]*\n){5})',text)
    eq=[]
    for block in raw:
        row=[]
        for line in block.splitlines():
            p=[x.strip() for x in line.split(',')]
            row.append((p[0],int(p[1]),float(p[2])))
        eq.append(row)
    return eq

def polygon_area_xz(points):
    cx=sum(p[0] for p in points)/len(points); cz=sum(p[2] for p in points)/len(points)
    ix=sorted(range(len(points)),key=lambda i:math.atan2(points[i][2]-cz,points[i][0]-cx))
    return abs(sum(points[ix[i]][0]*points[ix[(i+1)%len(ix)]][2]-points[ix[(i+1)%len(ix)]][0]*points[ix[i]][2] for i in range(len(ix))))/2.0

def audit(tag,odb_path,inp_path):
    eq=parse_equations(inp_path)
    db=openOdb(odb_path,readOnly=True); a=db.rootAssembly
    out={'equation_blocks':len(eq),'groups':{},'steps':{}}
    try:
        groups={}
        coeffsum=[]
        for terms in eq:
            top,dof,c0=terms[0]
            groups.setdefault(top,{})[dof]=terms
            coeffsum.append(abs(sum(x[2] for x in terms)))
        out['unique_tendon_top_sets']=len(groups)
        out['max_abs_equation_coefficient_sum']=max(coeffsum)
        for top,bydof in sorted(groups.items()):
            if len(bydof)!=3: raise RuntimeError('not three DOFs: '+top)
            ref=bydof[1]
            anchor_names=[x[0] for x in ref[1:]]
            anchor_nodes=[]
            for name in anchor_names:
                anchor_nodes.append(a.nodeSets[name].nodes[0][0])
            pts=[tuple(float(v) for v in n.coordinates) for n in anchor_nodes]
            tendon_node=a.nodeSets[top].nodes[0][0]
            out['groups'][top]={
                'dofs':sorted(bydof.keys()),'anchor_sets':anchor_names,
                'anchor_node_labels':[int(n.label) for n in anchor_nodes],
                'anchor_coordinates_m':[list(p) for p in pts],
                'tendon_top_instance':tendon_node.instanceName,'tendon_top_node_label':int(tendon_node.label),
                'tendon_top_coordinates_m':[float(v) for v in tendon_node.coordinates],
                'anchor_patch_projected_area_xz_m2':polygon_area_xz(pts),
                'anchor_patch_center_radius_m':math.sqrt((sum(p[0] for p in pts)/4.0)**2+(sum(p[2] for p in pts)/4.0)**2),
                'equation_coefficients_by_dof':{str(d):[float(x[2]) for x in bydof[d]] for d in sorted(bydof)} }
        for sn in ('PT_BALANCE','Gravity'):
            fr=db.steps[sn].frames[-1]; U={}
            for b in fr.fieldOutputs['U'].bulkDataBlocks:
                if b.instance:
                    ud=U.setdefault(b.instance.name,{})
                    ud.update((int(l),tuple(float(v) for v in val)) for l,val in zip(b.nodeLabels,b.data))
            residual=[]
            for terms in eq:
                val=0.0
                for name,dof,coef in terms:
                    n=a.nodeSets[name].nodes[0][0]
                    val+=coef*U[n.instanceName][n.label][dof-1]
                residual.append(abs(val))
            sr=sorted(residual)
            out['steps'][sn]={'max_abs_constraint_residual_m':max(residual),'median_constraint_residual_m':sr[len(sr)//2],
                              'p95_constraint_residual_m':sr[int(0.95*(len(sr)-1))]}
    finally: db.close()
    return out

result={tag:audit(tag,*pair) for tag,pair in PAIRS.items()}
open(OUT,'w').write(json.dumps(result,indent=2,allow_nan=False)+'\n')
print(json.dumps({k:{'equation_blocks':v['equation_blocks'],'unique_tendon_top_sets':v['unique_tendon_top_sets'],
 'max_abs_equation_coefficient_sum':v['max_abs_equation_coefficient_sum'],'steps':v['steps'],
 'patch_area_min_m2':min(x['anchor_patch_projected_area_xz_m2'] for x in v['groups'].values()),
 'patch_area_max_m2':max(x['anchor_patch_projected_area_xz_m2'] for x in v['groups'].values()),
 'patch_radius_min_m':min(x['anchor_patch_center_radius_m'] for x in v['groups'].values()),
 'patch_radius_max_m':max(x['anchor_patch_center_radius_m'] for x in v['groups'].values())} for k,v in result.items()},indent=2))
