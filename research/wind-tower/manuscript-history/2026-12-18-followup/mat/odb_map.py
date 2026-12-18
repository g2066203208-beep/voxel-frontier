"""abaqus python odb_map.py PATH_WITH_K05_N100_N120 [OUT]  # read only"""
from odbAccess import openOdb
from abaqusConstants import ON, INTEGRATION_POINT, ELEMENT_NODAL
import numpy as np
from pathlib import Path
import hashlib, sys, json, csv

root=Path(sys.argv[1])
dest=Path(sys.argv[2]) if len(sys.argv)>2 else Path(__file__).resolve().parent
dest.mkdir(exist_ok=True,parents=True)
perm=[0,1,3,2,4,5,7,6]
corner=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]])
def weights(order):
    return np.prod(1+order[:,None,:]*corner[None,:,:]/np.sqrt(3),axis=2)/8
W=weights(corner[perm])
full=[]
trace={}

def digest(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda:f.read(4<<20),b""):
            h.update(chunk)
    return h.hexdigest()

def scan(o,tag,log):
    a=o.rootAssembly.instances['FLANGE_SOLID-1']
    anchors={o.rootAssembly.nodeSets["FL_A%02d_%d"%(i,j)].nodes[0][0].label:(i,j)
             for i in range(1,37) for j in range(1,5)}
    assert len(anchors)==144 and anchors[8376]==(4,1)
    n={q.label:list(q.coordinates) for q in a.nodes}
    c={e.label:list(e.connectivity) for e in a.elements}
    assert len(c)==6912 and len(n)==10368 and c[4992][7]==8376
    con=np.array([c[i] for i in range(1,6913)])
    q=np.array([[n[k] for k in el] for el in con],float)
    xyz=(W@q).reshape(-1,3)
    rad=np.hypot(xyz[:,0],xyz[:,2])
    top=con[:,perm].ravel()
    u=np.array([[(n[k][0],n[k][2]) for k,(ii,j) in anchors.items() if ii==i] for i in range(1,37)])
    ids=np.array([[k for k,(ii,j) in anchors.items() if ii==i] for i in range(1,37)])
    assert u.shape==(36,4,2)
    for step in ["PT_BALANCE","Gravity"]:
        f=o.steps[step].frames[-1]
        assert f.frameValue==1
        def field(key,pos=INTEGRATION_POINT):
            subset=f.fieldOutputs[key].getSubset(region=a,position=pos,readOnly=ON)
            assert len(subset.bulkDataBlocks)==1
            b=subset.bulkDataBlocks[0]
            data=np.array(b.data,float)
            assert np.isfinite(data).all()
            labs=np.array(b.elementLabels)
            if pos==INTEGRATION_POINT:
                ip=np.array(b.integrationPoints)
                ix=np.lexsort((ip,labs))
                assert np.array_equal(labs[ix],np.repeat(np.arange(1,6913),8))
                assert np.array_equal(ip[ix],np.tile(np.arange(1,9),6912))
                return data[ix]
            ix=np.argsort(labs,kind="stable")
            assert np.array_equal(labs[ix],np.repeat(np.arange(1,6913),8))
            assert np.array_equal(np.array(b.nodeLabels)[ix],con.ravel())
            return data[ix]
        s=field("S").reshape(-1,8,6)/1e6
        en=field("S",ELEMENT_NODAL).reshape(-1,8,6)/1e6
        err=float(np.max(abs(np.linalg.inv(W)@s-en)))
        wrong=float(np.max(abs(np.linalg.inv(weights(corner))@s-en)))
        assert err<1e-3 and wrong>1.
        pe=field("PEEQ").ravel()
        active=np.flatnonzero(pe>1e-8)
        band=active[abs(rad[active]-1.75)<=.05]
        xz=xyz[band][:,[0,2]]
        dist=np.linalg.norm(xz[:,None,:]-u.reshape(1,-1,2),axis=2)
        ix=np.argmin(dist,axis=1)
        d=1000*dist[np.arange(len(ix)),ix]
        count=np.bincount(ix//4,minlength=36)
        j=int(np.argmax(pe))
        log[step]=dict(max_extrapolation_error_MPa=err,wrong_order_error_MPa=wrong,all_positive=len(active),
            anchor_positive=len(band),per_anchor=count.tolist(),n_corner_in_equation=sum(int(top[k]) in anchors for k in band),
            n_on_touching_element=sum(bool(anchors.keys() & set(con[k//8])) for k in band),
            nearest_anchor_node_plan_mm=[float(min(d)),float(max(d))],max_peeq=float(pe[j]),
            max_id=[j//8+1,j%8+1],max_corresponding_node=int(top[j]),max_el_anchor_nodes=sorted(int(k) for k in c[j//8+1] if k in anchors))
        print(tag,step,len(active),len(band),min(count),max(count),err,wrong)
        for k,idx,mm in zip(band,ix,d):
            node=int(ids.ravel()[idx])
            i,j=anchors[node]
            full.append(dict(case=tag,step=step,el=k//8+1,ip=k%8+1,PEEQ=pe[k],r_m=rad[k],
                x_m=xyz[k,0],y_m=xyz[k,1],z_m=xyz[k,2],closest_plan_anchor=i,point=j,
                closest_plan_node=node,offset_xz_mm=mm,natural_corner_node=top[k],
                equation_nodes_in_element=" ".join(str(v) for v in con[k//8] if v in anchors)))

for tag in ("K05","N100","N120"):
    p=(root/tag/"run.odb").resolve()
    trace[tag]=dict(odb_sha256=digest(p))
    odb=openOdb(path=str(p),readOnly=True)
    try:
        scan(odb,tag,trace[tag])
    finally:
        odb.close()
    assert trace[tag]["odb_sha256"]==digest(p)
with (dest/"peeq_map.csv").open("w",newline="") as f:
    writer=csv.DictWriter(f,fieldnames=list(full[0]),lineterminator="\n")
    writer.writeheader()
    writer.writerows(full)
(dest/"ip_check.json").write_bytes((json.dumps(trace,indent=2)+"\n").encode("ascii"))
