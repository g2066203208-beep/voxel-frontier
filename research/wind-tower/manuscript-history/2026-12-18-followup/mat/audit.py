"""Read-only geometry/transfer and fixed-demand study for #52. No solver or ODB writes.
python audit.py REPOSITORY PATH_TO_EXTRACTED_native [OUT]
Python >=3.9, Git with the pinned commit. B100/B120 under native. N100/N120 next to native.
"""
import csv, io, json, math, re, sys, subprocess, hashlib
from pathlib import Path

SHA = "37da31b00fa698e72c503ebfe279649fd5b1db9b"
W = "research/wind-tower/"
H = W + "manuscript-history/"
N = H + "2026-12-18-native-i9/"
B = H + "2026-12-17-inner-ring-study/"
X = W + "experiments/FLANGE_INNER_RING_20261217/"
probes = {100:"637d3cbdffadcfcc824a0338899476b587684bb6b17524963c91b5fab44267f2",
          120:"7369c839aaca556018afa3b206e9af87aeab349fd13432d3b30d4cb24be7ae10"}
repo, native = map(Path, sys.argv[1:3])
dest = Path(sys.argv[3]) if len(sys.argv) > 3 else Path(__file__).resolve().parent
dest.mkdir(exist_ok=True, parents=True)
report = dict(commit=SHA, input_sha256={}, geometry={}, cases={})

def digest(b):
    return hashlib.sha256(b).hexdigest()

def git(*args):
    return subprocess.check_output(["git","-C", str(repo), *args])

def read(path):
    b = git("cat-file","blob",SHA+":"+path)
    report["input_sha256"][path] = digest(b)
    if path in reviewed:
        assert hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest() == reviewed[path]
    return b.decode("utf8")

def write_table(name, rows):
    with (dest/name).open("w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

reviewed = {}
reviewed = json.loads(read(N+"independent_review.json"))["source_blob_sha"]
for path in [N+"extract.py", N+"build.py", X+"transfer_r4.py", B+"engineering_review.md"]:
    read(path)
keys = ["Q420","材质证明","质保","炉批","供货","焊接工艺","锻件","采购单","交货"]
names = git("-c","core.quotepath=false","ls-tree","-rz","--name-only",SHA).decode().strip("\0").split("\0")
ms = read("public/thesis-studio/editor-data/manuscript-advisor-v31.json")
report["scope"] = dict(file_count=len(names), filenames={k:[s for s in names if k.lower() in s.lower()] for k in keys},
                       manuscript={k:ms.lower().count(k.lower()) for k in keys})

def parse_labels(part, header, tp):
    rows = part.split(header+"\n",1)[1].split("*",1)[0].strip().splitlines()
    return {int(a):tuple(map(tp,b)) for a,*b in (line.split(",") for line in rows)}

def geometry(thickness):
    ident = "B%d" % thickness
    path = ident+"/probe.inp"
    data = (native/path).read_bytes()
    src = B+"native_checks/"+ident+"/source.json"
    raw = (native/ident/"source.json").read_bytes()
    assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==git("rev-parse",SHA+":"+src).decode().strip()
    manifest = json.loads(raw)
    report["input_sha256"][src] = digest(raw)
    report["input_sha256"][path] = digest(data)
    assert digest(data) == probes[thickness] == manifest["probe_sha"]
    text = data.decode("utf8").replace("\r\n","\n")
    def part(name):
        return text.split("*Part, name="+name+"\n")[1].split("*End Part")[0]
    fl,pt = part("FLANGE_SOLID"),part("PT_36X15P2")
    nodes = parse_labels(fl,"*Node",float)
    elems = parse_labels(fl,"*Element, type=C3D8I",int)
    strands = parse_labels(pt,"*Element, type=T3D2",int)
    tips = parse_labels(pt,"*Node",float)
    assert (len(nodes),len(elems),len(strands)) == (10368,6912,36)
    assert "0.00112," in pt and "*Transform" not in text
    assert re.search(r"\*Instance, name=FLANGE_SOLID-1, part=FLANGE_SOLID\n\s*0\.,\s*112\.,\s*0\.\n\*End Instance",text)
    assert "*Instance, name=PT_36X15P2-1, part=PT_36X15P2\n*End Instance" in text
    radius = [math.hypot(x,z) for x,y,z in nodes.values()]
    od = 2*max(radius)
    assert abs(od-4.97)<1e-6 and abs(max(y for x,y,z in nodes.values())*1000-thickness)<1e-4
    old = re.findall(r"^\*Solid Section, elset=SET_ALL, material=(Q355_\w+)$",fl,re.M)
    assert len(old)==1
    base = text.split("*Material, name="+old[0]+"\n")[1].split("*Material,")[0]
    assert "*Density\n7850.,\n*Elastic\n 2.06e+11, 0.3\n*Plastic\n" in base
    assert float(base.split("*Plastic\n")[1].strip().split(",")[0]) == {100:315,120:295}[thickness]*1e6
    new_name="Q420N_TEST_%d"%thickness
    inp="N%d/run.inp"%thickness
    b=(native.parent/inp).read_bytes()
    report["input_sha256"][inp]=digest(b)
    txt=b.decode("utf8").replace("\r\n","\n")
    card=txt.split("*Material, name="+new_name+"\n")[1].split("*Material,")[0]
    fy={100:360,120:340}[thickness]
    assert card==base.split("*Plastic\n")[0]+"*Plastic\n %.2fe+08,0.\n"%(fy/100)
    assert txt.count(new_name)==2 and fl.replace(old[0],new_name) in txt and pt in txt
    assert re.findall(r"(?m)^\*Equation\n5\n(?:[^\n]+\n){5}",txt)==re.findall(r"(?m)^\*Equation\n5\n(?:[^\n]+\n){5}",text)
    assert re.findall(r"(?m)^\*Step, name=(\w+)",txt)==["PT_BALANCE","Gravity"]
    assert "1.28e+09" in txt
    report.setdefault("new_cards",{})[inp]=dict(name=new_name,fy_MPa=fy,card=card.splitlines())
    sets = {s:int(k) for s,k in re.findall(r"(?m)^\*Nset, nset=(FL_A\d+_\d+|SET_PT_TOP_NODE_\d+), instance=(?:FLANGE_SOLID|PT_36X15P2)-1\n\s*(\d+),",text)}
    assert len(sets)==180
    eq = {}
    for block in re.findall(r"(?m)^\*Equation\n5\n((?:[^\n]+\n){5})",text):
        first,*terms = [line.split(", ") for line in block.splitlines()]
        i,d=int(first[0][-2:]),int(first[1])
        assert strands[i][1] == sets[first[0]] and float(first[2])==1.
        assert all(int(j)==d and s.startswith("FL_A%02d_"%i) for s,j,v in terms)
        eq[i,d] = {sets[s]:-float(v) for s,j,v in terms}
    assert len(eq)==108
    weights,origin,errors = {},{},[]
    for i,(bot,top) in strands.items():
        assert all(tips[bot][j]==tips[top][j] for j in (0,2))
        weights[i]=a=eq[i,2]
        assert len(a)==4 and min(a.values())>0 and a==eq[i,1]==eq[i,3]
        center=[sum(w*nodes[k][j] for k,w in a.items())/sum(a.values()) for j in range(3)]
        dx,dy,dz=[x-y for x,y in zip(center,tips[top])]
        errors.append((abs(sum(a.values())-1), math.hypot(dx,dz)*1000, abs(dy+112)*1000))
        for k,w in a.items():
            assert k not in origin
            origin[k]=(i,w)
    assert len(origin)==144
    report["geometry"][ident] = dict(material=old[0],od_m=od,id_m=2*min(radius),n_eq=len(eq),
        n_anchor_nodes=len(origin),max_weight_sum_error=max(t[0] for t in errors),
        max_eccentricity_xz_mm=max(t[1] for t in errors),max_y_mismatch_mm=max(t[2] for t in errors),
        min_width_without_allowance_mm=4970,square_stock_without_allowance_t=4.97**2*thickness/1000*7.85,
        min_weight=min(w for i,w in origin.values()),max_weight=max(w for i,w in origin.values()),
        node8376=origin[8376],el4992=elems[4992])
    return nodes,elems,weights,origin

geo={t:geometry(t) for t in (100,120)}
assert geo[100][1:]==geo[120][1:]
frames,screen=[],[]
corners=[(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]
order=[0,1,3,2,4,5,7,6] # checked by direct extrapolation against native output in odb_map.py
def at_ip(geometry,e,ip):
    n,els,_,_=geometry
    wt=[math.prod(1+u*v/math.sqrt(3) for u,v in zip(c,corners[order[ip-1]]))/8 for c in corners]
    return tuple(sum(w*n[k][j] for w,k in zip(wt,els[e])) for j in range(3))

def screen_case(tag,thickness,rows,neq=False):
    peak=max(rows,key=lambda r:r["flange"])
    if thickness==100:
        options=[("Q355",100,315),("Q390",100,340),("Q420N",100,360),("Q420N",105,340)]
    else:
        options=[("Q355",120,295),("Q390",120,320),("Q420N",120,340)]
    for grade,stock,fy in options:
        v=peak["flange"]
        screen.append(dict(case=tag,geometry_mm=thickness,grade=grade,nominal_blank_mm=stock,fy_MPa=fy,
            peak_s=peak["t"],peak_MPa=v,peak_ratio=v/fy,MPa_to_reference=fy-v,
            demand_increase_to_reference_pct=100*(fy/v-1),
            frames="" if neq else len(rows), above="" if neq else sum(r["flange"]>fy for r in rows),
            above_if_demand_plus_5pct="" if neq else sum(1.05*r["flange"]>fy for r in rows)))

def audit_case(tag,thickness):
    nodes,elems,weights,origin=geo[thickness]
    meta=json.loads(read(N+"data/"+tag+".json"))
    rows=[{k:float(v) for k,v in row.items()} for row in csv.DictReader(io.StringIO(read(N+"data/"+tag+".csv")))]
    assert len(rows)==meta["used"]
    assert abs(sum(rows[0]["PT%d"%i]*.00112 for i in weights)-meta["sum_PT_MN"]) < 1e-6
    diag=[]
    for r in rows:
        s11,s22,s33,s12,s13,s23 = [r["S"+s] for s in ("11","22","33","12","13","23")]
        vm=math.sqrt(((s11-s22)**2+(s22-s33)**2+(s33-s11)**2)/2 + 3*(s12**2+s13**2+s23**2))
        assert abs(vm-r["flange"])<1e-8
        e,ip=int(r["flange_el"]),int(r["flange_ip"])
        touch=sorted(set(elems[e]) & set(origin))
        x,y,z=at_ip(geo[thickness],e,ip)
        assert abs(math.hypot(x,z)-r["r"])<1e-10 and abs(y+112-r["Y"])<1e-9
        near=elems[e][order[ip-1]]
        i,w=origin.get(near,(None,None))
        inband=abs(r["r"]-1.75)<=.05
        assert inband==(r["flange"]==r["anchor"])
        n={j:r["PT%d"%j]*1.12 for j in weights} # MPa * 1120 mm2 => kN
        assert abs(max(n.values())-r["PT"]*1.12)<1e-8
        total=sum(n.values())
        allocated=sum(n[j]*sum(a.values()) for j,a in weights.items())
        diag.append(dict(case=tag,t_s=r["t"],flange_MPa=r["flange"],el=e,ip=ip,r_m=r["r"],
            X_m=x,Y_m=112+y,Z_m=z,X_to_Z_deg=math.degrees(math.atan2(z,x))%360,
            S22_MPa=s22,tau_on_Y_MPa=math.hypot(s12,s23),anchor_band_MPa=r["anchor"],
            outer_MPa=r["outer"],in_anchor_band=int(inband),n_anchor_nodes_on_el=len(touch),
            corresponding_corner=near,anchor_of_corner=i,weight=w,corner_share_kN=w*n[i] if i else None,
            pt4_kN=n[4],node8376_share_kN=n[4]*origin[8376][1],max_pt_kN=max(n.values()),
            max_pt_id=int(r["PT_el"]),total_pt_kN=total,allocation_residual_N=1000*(allocated-total)))
    peak=max(diag,key=lambda r:r["flange_MPa"])
    assert abs(peak["flange_MPa"]-meta["peak"]["flange"][0])<1e-8
    report["cases"][tag]=dict(used=len(diag),input_from_meta=meta["inp"],odb_from_meta=meta["odb"],
       gravity_PEEQ_max=meta["static_PEEQ"],flange_peak=peak,
       n_in_band=sum(d["in_anchor_band"] for d in diag),
       n_touching=sum(d["n_anchor_nodes_on_el"]>0 for d in diag),
       n_corner=sum(d["anchor_of_corner"] is not None for d in diag),
       max_residual_N=max(abs(d["allocation_residual_N"]) for d in diag),
       peak_band_MPa=max(r["anchor"] for r in rows),peak_outer_MPa=max(r["outer"] for r in rows))
    frames.extend(diag)
    screen_case(tag,thickness,rows)

for tag in ("W100","W","C100","C","H22","K03","K05"):
    audit_case(tag,120 if tag in ("W","C") else 100)
assert len(frames)==832
for t in (100,120):
    data = csv.DictReader(io.StringIO(read(B+"EQ04_native/%d_response.csv"%t)))
    dyn=[dict(t=float(r["time_s"]),flange=float(r["flange_MPa"])) for r in data if int(r["frame"])>=0]
    assert len(dyn)==(1 if t==100 else 81) # only the prior peak was supplied for the 100 mm dynamic case
    screen_case("EQ04_%d"%t,t,dyn,True)
write_table("anchor.csv",frames)
write_table("screen.csv",screen)
(dest/"audit.json").write_bytes((json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False)+"\n").encode())
print("OK:", len(frames), "field frames,", len(screen),"fixed-demand rows")
