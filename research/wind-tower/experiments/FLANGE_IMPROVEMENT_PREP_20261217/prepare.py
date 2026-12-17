"""Source-based flange load paths and controlled geometry variants; never starts a solver."""
from __future__ import annotations
import argparse,collections,csv,hashlib,json,math,re,sys
from pathlib import Path
import numpy as np
METHOD=Path(__file__).resolve().parents[1]/'FLANGE_SECTION_PATHS_20261217'
if not METHOD.is_dir():
    raise FileNotFoundError('Keep this script beside the existing FLANGE_SECTION_PATHS_20261217 directory')
sys.path.insert(0,str(METHOD))
from flange_section_geometry import parse_part,blocks,attr,ip_geometry,surface_polygons,EXPECTED

def sha(b):return hashlib.sha256(b).hexdigest()
def write_json(p,obj):p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def nsets(text):
    a=re.search(r'(?ims)^\*Assembly[^\n]*\n(.*?)^\*End Assembly',text)[1];out={}
    for h,ls in blocks(a):
        if h.split(',')[0].lower()=='*nset':
            name=attr(h,'nset');inst=attr(h,'instance');ids=[v.strip() for l in ls for v in l.split(',') if v.strip()]
            if ', generate' in h.lower():ids=[str(i) for q in range(0,len(ids),3) for i in range(int(ids[q]),int(ids[q+1])+1,int(ids[q+2]))]
            out[name.upper()]={'instance':inst,'labels':ids}
    return out

def footprint_columns(f):
    cols=collections.defaultdict(list)
    for e,ids in f['elements'].items():
        x=np.array([f['nodes'][n] for n in ids]);lo=x[np.isclose(x[:,1],x[:,1].min(),rtol=0,atol=1e-9)]
        cols[tuple(sorted(tuple(np.round(p[[0,2]],8)) for p in lo))].append(e)
    return {e:sorted(col,key=lambda n:np.mean([f['nodes'][k][1] for k in f['elements'][n]])) for col in cols.values() for e in col}

def clipped_shape(r):
    # Actual native reference radii delimit the plateau and transition zones.
    for knot in (1.82,1.985,2.22,2.34):
        if abs(r-knot)<1e-6:r=knot;break
    return float(np.interp(r,[0,1.82,1.985,2.22,2.34,10],[0,0,1,1,0,0]))

def generate(inp:Path,out:Path):
    raw=inp.read_bytes();digest=sha(raw)
    if digest not in EXPECTED:raise ValueError('Select exact archived original or paired native input')
    out.mkdir(parents=True,exist_ok=False);text=raw.decode('utf8');f=parse_part(text,'FLANGE_SOLID');steel=parse_part(text,'SSEG_01');concrete=parse_part(text,'CSEG_31')
    assert len(f['elements'])==6912 and len(f['nodes'])==10368
    assert np.allclose(f['translation'],[0,112,0],rtol=0,atol=0)
    sets=nsets(text);anchors=[];anchor_nodes=set()
    for h,ls in blocks(text):
        if h.split(',')[0].lower()!='*equation' or len(ls)!=6:continue
        first=[s.strip() for s in ls[1].split(',')]
        if not first[0].startswith('SET_PT_TOP_NODE_') or int(first[1])!=2:continue
        patch=[];w=[]
        for l in ls[2:]:
            name,dof,coef=[x.strip() for x in l.split(',')];st=sets[name.upper()]
            assert st['instance']=='FLANGE_SOLID-1' and len(st['labels'])==1 and int(dof)==2
            node=int(st['labels'][0]);anchor_nodes.add(node);patch.append(f['nodes'][node]+f['translation']);w.append(-float(coef))
        w=np.array(w);p=np.array(patch);assert abs(w.sum()-1)<3e-6
        centre=(w[:,None]*p).sum(0)/w.sum()
        anchors.append({'name':first[0],'equation_weights':w.tolist(),'flange_nodes':[int(sets[l.split(',')[0].strip().upper()]['labels'][0]) for l in ls[2:]],'reference_position_m':centre.tolist(),'radius_m':float(np.linalg.norm(centre[[0,2]])),'patch_radii_m':np.linalg.norm(p[:,[0,2]],axis=1).tolist()})
    assert len(anchors)==36 and len(anchor_nodes)==144
    bottom=[n for n,p in f['nodes'].items() if abs(p[1])<1e-10]
    steel_faces=surface_polygons(steel,'SURF_BOTTOM');bearing_faces=surface_polygons(f,'SURF_BEARING')
    sb=np.vstack([x for _,_,x in steel_faces]);bf=np.vstack([x for _,_,x in bearing_faces])
    sr=np.linalg.norm(sb[:,[0,2]],axis=1);br=np.linalg.norm(bf[:,[0,2]],axis=1)
    byel=footprint_columns(f)
    targets=[];paths=[];p_nodes={};p_elements={}
    for case,e,ip,t,step in [('EQ04',6082,6,28.,'R4_EQ04_ONLY'),('WIND600_EQ04',6114,5,57.,'R4_WIND600_EQ04')]:
        xyz=np.array([f['nodes'][n]+f['translation'] for n in f['elements'][e]]);pt=ip_geometry(xyz)[0][ip-1];col=byel[e]
        row={'case':case,'element':e,'integration_point':ip,'time_s':t,'dynamic_step':step,'base_step':'Gravity','column_bottom_to_top':col,'position_m':pt.tolist(),'radius_m':float(np.linalg.norm(pt[[0,2]])),'under_steel_wall_projection':False,'above_bearing_band':bool(min(br)<=np.linalg.norm(pt[[0,2]])<=max(br))}
        targets.append(row)
        for el in col:
            ids=f['elements'][el];p_elements[str(el)]={'connectivity':ids,'type':'C3D8I'}
            for n in ids:p_nodes[str(n)]=(f['nodes'][n]+f['translation']).tolist()
        for lateral in range(4):
            pts=[]
            for el in col:
                x=np.array([f['nodes'][n]+f['translation'] for n in f['elements'][el]]);ips,jac=ip_geometry(x)
                lo,hi=x[:,1].min(),x[:,1].max()
                for q in (lateral,lateral+4):pts.append({'element':el,'integration_point':q+1,'section_point':0,'position_m':ips[q].tolist(),'weight_m':float((hi-lo)/2)})
            pts.sort(key=lambda q:q['position_m'][1]);x,z=pts[0]['position_m'][0],pts[0]['position_m'][2];r=math.hypot(x,z);basis=[[x/r,0,z/r],[z/r,0,-x/r],[0,1,0]]
            paths.append({'id':f'C{e}_L{lateral+1}','case':case,'anchor_element':e,'elements_bottom_to_top':col,'points':pts,'thickness_m':.100000001,'y_bottom_m':112.,'y_top_m':112.100000001,'basis_rows_r_t_y':basis})
    plan={'schema':1,'instance':'FLANGE_SOLID-1','coordinates':'global undeformed reference in m','element_type':'C3D8I','source_inp_sha256':digest,'source_allowed_inp_hashes':sorted(EXPECTED),'nodes':p_nodes,'elements':p_elements,'control_points':targets,'paths':paths,'path_count':8,'element_count':6,'sample_count':48,'read_request':'one dynamic control frame and preceding Gravity final frame per case; only the matching 3 elements; 96 S records total over both cases','solver_invoked':False}
    write_json(out/'control_frame_plan.json',plan);write_json(out/'native_anchor_geometry.json',anchors)
    # Integrate physical volume on the actual mesh, not an idealized circular annulus.
    def volume(nodes):
        v=0.;minj=float('inf')
        for ids in f['elements'].values():
            _,jac=ip_geometry(np.array([nodes[n] for n in ids]));v+=float(jac.sum());minj=min(minj,float(jac.min()))
        return v,minj
    original_volume,original_j=volume(f['nodes']);rho=7850.;part=re.search(r'(?ims)^\*Part,\s*name=FLANGE_SOLID\s*\n.*?^\*End Part[^\n]*',text)[0]
    records=[]
    for name,dt in [('G0',0.),('G20',.02),('G40',.04)]:
        new={n:p.copy() for n,p in f['nodes'].items()};changed=[]
        for n,p in f['nodes'].items():
            dy=dt*clipped_shape(float(np.linalg.norm(p[[0,2]])))*p[1]/.100000001
            if dy>1e-12:new[n][1]+=dy;changed.append([n,*p.tolist(),*new[n].tolist()])
        assert all(np.array_equal(new[n],f['nodes'][n]) for n in bottom+list(anchor_nodes))
        steel_zone=[n for n,p in f['nodes'].items() if np.linalg.norm(p[[0,2]])>=2.34-1e-9]
        assert all(np.array_equal(new[n],f['nodes'][n]) for n in steel_zone)
        v,jmin=volume(new)
        lines=[];nodeblock=False
        for line in part.splitlines():
            if line.startswith('*'):nodeblock=line.strip().lower()=='*node'
            if nodeblock and line and not line.startswith('*'):
                label=int(line.split(',')[0]);p0=f['nodes'][label];p1=new[label]
                if not np.array_equal(p0,p1):line=f'{label}, {p1[0]:.12g}, {p1[1]:.12g}, {p1[2]:.12g}'
            lines.append(line)
        output='\n'.join(lines)+'\n'
        (out/(name+'_flange_part.inp')).write_text(output)
        with (out/(name+'_node_changes.csv')).open('w',newline='') as h:
            w=csv.writer(h);w.writerow(['node','old_x_m','old_y_m','old_z_m','new_x_m','new_y_m','new_z_m']);w.writerows(changed)
        records.append({'case':name,'max_added_thickness_mm':dt*1000,'max_thickness_mm':100+dt*1000,'original_nodes':len(new),'elements':len(f['elements']),'changed_nodes':len(changed),'volume_m3':v,'mass_kg':rho*v,'added_mass_kg':rho*(v-original_volume),'relative_added_flange_mass_percent':100*(v/original_volume-1),'min_gauss_jacobian_m3':jmin,'plateau_area_per_unit_width_ratio':(0.1+dt)/.1,'plateau_second_moment_ratio':((.1+dt)/.1)**3,'anchor_nodes_unchanged':True,'bearing_plane_unchanged':True,'steel_interface_unchanged':True,'constitutive_comparison':'same original Q355_FLANGE_PLATE_T100 numerical material, 315 MPa perfect plasticity; geometry-only factor study, not a thickness-grade procurement specification','file':name+'_flange_part.inp'})
    assert abs((records[2]['volume_m3']-original_volume)-2*(records[1]['volume_m3']-original_volume))<1e-10
    with (out/'geometry_comparison.csv').open('w',newline='') as h:
        w=csv.DictWriter(h,fieldnames=list(records[0]));w.writeheader();w.writerows(records)
    bearing_inner_nominal=1.985;anchor_radius=np.array([a['radius_m'] for a in anchors])
    result={'source_inp_sha256':digest,'flange_translation_m':f['translation'].tolist(),'source_part_sha256':sha(part.encode()),'anchor_count':36,'anchor_node_count':len(anchor_nodes),'anchor_radius_range_m':[float(anchor_radius.min()),float(anchor_radius.max())],'nominal_bearing_inner_radius_m':bearing_inner_nominal,'actual_bearing_node_radius_range_m':[float(min(br)),float(max(br))],'steel_bottom_node_radius_range_m':[float(min(sr)),float(max(sr))],'anchor_to_nominal_bearing_inner_offset_mm':float((bearing_inner_nominal-anchor_radius.mean())*1000),'control_points':targets,'geometry_profile':{'radius_knots_m':[1.82,1.985,2.22,2.34],'added_thickness_shape':[0,1,1,0],'scale_mm':[0,20,40],'interpretation':'author-selected one-factor sensitivity geometry; no improvement claimed'},'geometry_cases':records,'original_volume_m3':original_volume,'original_mass_kg':original_volume*rho,'solver_invoked':False,'new_structural_response':False,'scope':'Actual load-path geometry and source-derived one-factor part variants. No original full input modified, no new stress results. Case values are proposed numerical parameters, not dimensions attributed to reference literature.'}
    result['files']={p.name:{'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())} for p in out.iterdir() if p.is_file()}
    write_json(out/'receipt.json',result)
    print('GEOMETRY_VARIANTS_PREPARED',json.dumps({k:v for k,v in result.items() if k not in ('files','control_points')},ensure_ascii=False))
    return result
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--inp',type=Path,required=True);a.add_argument('--out',type=Path,required=True);arg=a.parse_args();generate(arg.inp,arg.out)
