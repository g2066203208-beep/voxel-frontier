"""Prepare native through-thickness sampling paths. No Abaqus imports or solve.
Abaqus 2025 solid library supplies C3D8 node/face and integration-point numbering.
All coordinates are undeformed reference coordinates, in metres.
"""
from __future__ import annotations
import argparse, collections, csv, hashlib, json, math, re
from pathlib import Path
import numpy as np

EXPECTED = {'5eb50f015b4137af578eeeba3680646f022c5b3bd613c65710d017cf5cd4744f',
            'c51650b7ba732546e45d0152399954793ea7962b6b29a08b9edcde844eb1eef5'}
NODES_NAT = np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],
                      [-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],float)
# IP 3 is adjacent to node 4, not node 3: official linear-brick IP output ordering.
IPS_NAT = np.array([[x,y,z] for z in (-1,1) for y in (-1,1) for x in (-1,1)],float)/math.sqrt(3)
FACES = {1:[0,1,2,3],2:[4,7,6,5],3:[0,4,5,1],4:[1,5,6,2],5:[2,6,7,3],6:[3,7,4,0]}
CONTROL = [(6756,6,'wind_and_combination'),(6734,5,'earthquake_envelope'),
           (6738,6,'earthquake_same_phase'),(6649,None,'historical_fatigue_element')]
SOURCES = [
'https://docs.software.vt.edu/abaqusv2025/English/SIMACAEELMRefMap/simaelm-r-3delem.htm',
'https://docs.software.vt.edu/abaqusv2025/English/SIMA3DXRefImages/e3dsolid-int-pts-nls.png',
'https://docs.software.vt.edu/abaqusv2025/English/SIMACAETHERefMap/simathe-c-stresslinear.htm']

def digest(path: Path)->str:
    return hashlib.sha256(path.read_bytes()).hexdigest()
def attr(header: str,key: str)->str|None:
    m=re.search(r'(?i)(?:^|,)\s*'+re.escape(key)+r'\s*=\s*([^,]+)',header)
    return m[1].strip() if m else None

def blocks(text: str):
    header=None;data=[]
    for raw in text.splitlines():
        line=raw.strip()
        if not line or line.startswith('**'):continue
        if line.startswith('*'):
            if header is not None:yield header,data
            header=line;data=[]
        else:data.append(line)
    if header is not None:yield header,data

def parse_part(text: str,name: str):
    match=re.search(r'(?ims)^\*Part,\s*name='+re.escape(name)+r'\s*\n.*?^\*End Part[^\n]*',text)
    if not match:raise ValueError('Missing actual part '+name)
    nodes={};elements={};sets={};surfaces={};types=set()
    for h,lines in blocks(match[0]):
        key=h.split(',')[0].lower()
        if key=='*node':
            for line in lines:
                a=line.split(',');nodes[int(a[0])]=np.array([float(x) for x in a[1:4]])
        elif key=='*element':
            types.add(attr(h,'type').upper())
            for line in lines:
                a=[int(x) for x in line.split(',') if x.strip()];elements[a[0]]=a[1:]
        elif key=='*elset':
            a=[v.strip() for line in lines for v in line.split(',') if v.strip()]
            if re.search(r'(?i),\s*generate\b',h):
                if len(a)%3:raise ValueError('Invalid generated element set')
                a=[n for i in range(0,len(a),3) for n in range(int(a[i]),int(a[i+1])+1,int(a[i+2]))]
            else:a=[int(v) if v.isdigit() else v for v in a]
            sets[attr(h,'elset')]=a
        elif key=='*surface':surfaces[attr(h,'name')]=lines
    instance=re.search(r'(?ims)^\*Instance,\s*name='+re.escape(name)+r'-1,\s*part='+re.escape(name)+r'\s*\n(.*?)^\*End Instance',text)
    if not instance:raise ValueError('Missing instance '+name)
    placement=[x for x in instance[1].splitlines() if x.strip() and not x.startswith('**')]
    if len(placement)!=1:raise ValueError('Expected one native translation, no assumed rotation')
    translation=np.array([float(v) for v in placement[0].split(',') if v.strip()])
    if len(translation)!=3:raise ValueError('Unsupported assembly placement')
    return dict(nodes=nodes,elements=elements,sets=sets,surfaces=surfaces,types=types,translation=translation)

def set_elements(part,name):
    out=[]
    for v in part['sets'][name]:
        out.extend(set_elements(part,v) if isinstance(v,str) else [v])
    return out

def surface_polygons(part,surface):
    result=[]
    for line in part['surfaces'][surface]:
        name,face=[x.strip() for x in line.split(',')]
        for e in set_elements(part,name):
            ids=[part['elements'][e][i] for i in FACES[int(face[1:])]]
            xyz=np.array([part['nodes'][n]+part['translation'] for n in ids])
            result.append((e,ids,xyz))
    return result

def point_in_convex(point,poly,tol=1e-10):
    v=np.roll(poly,-1,axis=0)-poly;d=point-poly
    cross=v[:,0]*d[:,1]-v[:,1]*d[:,0]
    return bool(np.all(cross>=-tol) or np.all(cross<=tol))
def surface_contains(polys,point):
    return any(point_in_convex(point,x[:,[0,2]]) for _,_,x in polys)

def ip_geometry(xyz):
    shape=np.prod(1+IPS_NAT[:,None,:]*NODES_NAT[None,:,:],axis=2)/8
    points=shape@xyz
    jac=[]
    for g in IPS_NAT:
        d=np.zeros((8,3))
        for a in range(3):
            other=[j for j in range(3) if j!=a]
            d[:,a]=NODES_NAT[:,a]*np.prod(1+NODES_NAT[:,other]*g[other],axis=1)/8
        jac.append(np.linalg.det(xyz.T@d))
    if min(jac)<=0:raise ValueError('Nonpositive reference Jacobian')
    return points,np.array(jac)

def generate(inp: Path,out: Path):
    sh=digest(inp)
    if sh not in EXPECTED:raise ValueError('Input identity not one of the archived baselines')
    if out.exists():raise FileExistsError('Use a new output directory')
    out.mkdir(parents=True)
    text=inp.read_text(encoding='utf8')
    f=parse_part(text,'FLANGE_SOLID');s=parse_part(text,'SSEG_01')
    assert len(f['nodes'])==10368 and len(f['elements'])==6912 and f['types']=={'C3D8I'}
    assert np.allclose(f['translation'],[0,112,0],atol=0,rtol=0)
    cent={e:np.mean([f['nodes'][n] for n in ids],axis=0)+f['translation'] for e,ids in f['elements'].items()}
    # Derive matching columns from reference footprint, not arithmetic element offsets.
    footprints=collections.defaultdict(list)
    for e,ids in f['elements'].items():
        x=np.array([f['nodes'][n] for n in ids]);bottom=x[np.isclose(x[:,1],x[:,1].min(),atol=1e-9,rtol=0)]
        assert len(bottom)==4
        key=tuple(sorted(tuple(np.round(v[[0,2]],8)) for v in bottom))
        footprints[key].append(e)
    assert len(footprints)==2304 and all(len(v)==3 for v in footprints.values())
    byel={e:col for col in footprints.values() for e in col}
    steel_polys=surface_polygons(s,'SURF_BOTTOM')
    bearing_polys=surface_polygons(f,'SURF_BEARING')
    face_counts=collections.Counter()
    for _,ids,_ in steel_polys:
        for k in range(4):face_counts[tuple(sorted([ids[k],ids[(k+1)%4]]))]+=1
    boundary=[]
    for edge,num in face_counts.items():
        if num==1:
            pts=np.array([s['nodes'][n]+s['translation'] for n in edge]);boundary.append((float(np.linalg.norm(pts[:,[0,2]],axis=1).mean()),pts[:,[0,2]]))
    radial_split=sum([min(v[0] for v in boundary),max(v[0] for v in boundary)])/2
    def edge_distance(p,inner):
        vals=[]
        for rad,(a,b) in boundary:
            if (rad<radial_split)!=inner:continue
            v=b-a;lam=np.clip((p-a)@v/(v@v),0,1);vals.append(np.linalg.norm(p-a-lam*v))
        return float(min(vals))
    paths=[];targets=[];rows=[];node_records={};elem_records={}
    for anchor,ip,role in CONTROL:
        col=sorted(byel[anchor],key=lambda e:cent[e][1])
        target=None
        for e in col:
            ids=f['elements'][e];xyz=np.array([f['nodes'][n]+f['translation'] for n in ids])
            points,jac=ip_geometry(xyz)
            elem_records[str(e)]={'connectivity':ids,'type':'C3D8I'}
            for n in ids:node_records[str(n)]=(f['nodes'][n]+f['translation']).tolist()
            for j,p in enumerate(points,1):
                rows.append({'anchor_element':anchor,'element':e,'integration_point':j,'x_m':p[0],'y_m':p[1],'z_m':p[2],'jacobian_m3':jac[j-1]})
            if e==anchor and ip:target=points[ip-1]
        for lateral in range(4):
            pts=[]
            for e in col:
                xyz=np.array([f['nodes'][n]+f['translation'] for n in f['elements'][e]])
                ips,jac=ip_geometry(xyz);lo=float(xyz[:,1].min());hi=float(xyz[:,1].max())
                for j in [lateral+1,lateral+5]:
                    pts.append({'element':e,'integration_point':j,'section_point':0,'position_m':ips[j-1].tolist(),'weight_m':(hi-lo)/2})
            pts.sort(key=lambda x:x['position_m'][1])
            assert len(pts)==6
            xx=np.array([v['position_m'] for v in pts]);ww=np.array([v['weight_m'] for v in pts])
            assert np.max(abs(xx[:,[0,2]]-xx[0,[0,2]]))<1e-7
            ylo=float(min(f['nodes'][n][1] for n in f['elements'][col[0]])+112)
            yhi=float(max(f['nodes'][n][1] for n in f['elements'][col[-1]])+112)
            thickness=yhi-ylo
            assert abs(thickness-.1)<1e-8 and abs(ww.sum()-thickness)<1e-12
            zz=xx[:,1]-(yhi+ylo)/2
            assert abs(ww@zz)<1e-13 and abs(ww@(zz**2)-thickness**3/12)<1e-14
            radius=float(np.linalg.norm(xx[0,[0,2]]));x,z=xx[0,[0,2]]
            basis=[[x/radius,0,z/radius],[z/radius,0,-x/radius],[0,1,0]]
            assert abs(np.linalg.det(basis)-1)<1e-12
            paths.append({'id':f'C{anchor}_L{lateral+1}','anchor_element':anchor,'role':role,'elements_bottom_to_top':col,
                'reference_xy_note':'global X/Z footprint; global Y is thickness','y_bottom_m':ylo,'y_top_m':yhi,'thickness_m':thickness,
                'basis_rows_r_t_y':basis,'points':pts,'inside_steel_bottom_projection':surface_contains(steel_polys,xx[0,[0,2]]),
                'inside_bottom_bearing_projection':surface_contains(bearing_polys,xx[0,[0,2]])})
        if ip:
            radial=float(np.linalg.norm(target[[0,2]]));rec={'element':anchor,'integration_point':ip,'role':role,'point_reference_m':target.tolist(),
                'radius_m':radial,'distance_to_top_mm':(112.100000001-target[1])*1000,
                'inside_steel_bottom_projection':surface_contains(steel_polys,target[[0,2]]),
                'inside_bottom_bearing_projection':surface_contains(bearing_polys,target[[0,2]]),
                'projected_steel_inner_edge_distance_mm':edge_distance(target[[0,2]],True)*1000,
                'projected_steel_outer_edge_distance_mm':edge_distance(target[[0,2]],False)*1000,
                'column_bottom_to_top':col}
            targets.append(rec)
    assert len(paths)==16 and len(elem_records)==12 and len(rows)==96
    ties=[(h,d) for h,d in blocks(text) if h.lower().startswith('*tie') and 'FLANGE' in h.upper()]
    assert len(ties)==2
    metadata={'schema':1,'instance':'FLANGE_SOLID-1','source_inp_sha256':sh,'source_allowed_inp_hashes':sorted(EXPECTED),
     'coordinates':'undeformed reference global coordinates in m','element_type':'C3D8I','element_count':len(elem_records),
     'path_count':len(paths),'sample_count':len(rows),'nodes':node_records,'elements':elem_records,
     'control_points':targets,'paths':paths,'native_tie_cards':[h+'\n'+'\n'.join(ls) for h,ls in ties],
     'sources':SOURCES,'solver_invoked':False,
     'scope':'Geometric sampling preparation and exact original interface mapping, not measured stress or damage.'}
    (out/'section_plan.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2)+'\n')
    with (out/'integration_point_positions.csv').open('w',newline='') as h:
        w=csv.DictWriter(h,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    with (out/'control_point_locations.csv').open('w',newline='') as h:
        w=csv.writer(h);w.writerow(['element','ip','role','column_bottom_to_top','x_m','y_m','z_m','r_m','depth_from_top_mm','steel_inner_edge_distance_mm','steel_outer_edge_distance_mm','under_steel_wall','over_bearing'])
        for r in targets:w.writerow([r['element'],r['integration_point'],r['role'],'/'.join(map(str,r['column_bottom_to_top'])),*r['point_reference_m'],r['radius_m'],r['distance_to_top_mm'],r['projected_steel_inner_edge_distance_mm'],r['projected_steel_outer_edge_distance_mm'],r['inside_steel_bottom_projection'],r['inside_bottom_bearing_projection']])
    (out/'selected_elements.txt').write_text(' '.join('--element '+str(e) for e in sorted(map(int,elem_records)))+'\n')
    receipt={'status':'GEOMETRY_AND_SECTION_PATHS_PREPARED','source_inp_sha256':sh,'columns':4,'elements':12,'lines':16,'original_ip_samples':96,'targets':targets,
      'scope':'Reference-geometry positions; no stress history synthesized','files':{p.name:{'sha256':digest(p),'bytes':p.stat().st_size} for p in out.iterdir()}}
    (out/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n')
    print('SECTION_GEOMETRY_RESULT',json.dumps(receipt,ensure_ascii=False))
    return metadata

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--inp',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();generate(a.inp,a.out)
