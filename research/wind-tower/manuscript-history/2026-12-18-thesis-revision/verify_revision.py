"""Structural and data-integrity audit; does not certify typesetting or Abaqus."""
from pathlib import Path
import json,re,hashlib,subprocess,csv
from PIL import Image,ImageDraw,ImageFont
from matplotlib import font_manager
P=Path
D=P("research/wind-tower/manuscript-history/2026-12-18-thesis-revision")
M=P("public/thesis-studio/editor-data/manuscript-advisor-v31.json")
m=json.loads(M.read_text());ch=m["chapters"];b=[x for c in ch for x in c["blocks"]];ids={x["id"]:x for x in b}
assert len(b)==len(ids)==1025
assert m["online_revision"]["version"]=="V31-R52-05"
assert sum(bool(x.get("equation_latex")) for x in b)==66
c=json.loads((D/"changes.json").read_text());assert c["before"]==997 and c["after"]==1025 and c["equations_preserved"]==66
r=json.loads((D/"figure_receipt.json").read_text())
def sha(p):return hashlib.sha256(P(p).read_bytes()).hexdigest()
for p,h in r["source_files_sha256"].items():assert sha(p)==h,p
O=P("public/thesis-studio/thesis-figures/V31-R52-05")
for p,h in r["outputs_sha256"].items():assert sha(O/p)==h,p
files=set(subprocess.check_output(["git","-c","core.quotepath=false","ls-tree","-r","--name-only","HEAD"]).decode().splitlines())
new_fig=[]
for x in b:
    if x.get("figure_asset") and not x["figure_asset"].startswith(("http://","https://")):
        path="public/thesis-studio/"+x["figure_asset"].lstrip("./")
        assert path in files or P(path).is_file(),path
        if "/V31-R52-05/" in path:
            new_fig.append(path);assert P(path).is_file()
assert len(new_fig)==10 and len(set(new_fig))==10,new_fig
for c0 in ch:
    if not re.match(r"^0[1-6]$",c0["id"]):continue
    for kind in ["图","表"]:
        numbers=[]
        for x in c0["blocks"]:
            if not (x.get("figure_asset") if kind=="图" else x["kind"]=="caption" and not x.get("figure_asset")):continue
            a=re.match(kind+r"\s*(\d+)[-－—](\d+)",x.get("text",""))
            if a:
                assert int(a[1])==int(c0["id"]),(x["id"],x["text"]);numbers.append(int(a[2]))
        assert numbers==list(range(1,len(numbers)+1)),(c0["id"],kind,numbers)
for key in ["r53-model-head","r53-spectrum-head","r53-native-history-head"]:
    assert ids["toc-"+key]["text"].strip()==ids[key]["text"]
assert "离散精度评价" in ids["v32-head-2-5-4"]["text"]
assert "C_{D,t}" not in ids["v8-082"]["text"]
assert len(ids["r53-model-tab"]["rows"])==9
assert len(ids["r53-spectrum-tab"]["rows"])==10
assert len(ids["r52-norm-tab"]["rows"])==4
assert len(ids["r53-native-peak-tab"]["rows"])==5
# Native figure gallery contact sheet, no manipulation of plotted values.
font=ImageFont.truetype(font_manager.findfont("Noto Sans CJK SC"),27)
images=sorted(O.glob("*.png"))
W,H=970,690
sheet=Image.new("RGB",(W*2,H*((len(images)+1)//2)),"#edf0f2");draw=ImageDraw.Draw(sheet)
for i,p in enumerate(images):
    im=Image.open(p).convert("RGB");im.thumbnail((W-24,H-52),Image.Resampling.LANCZOS)
    x=(i%2)*W;y=(i//2)*H
    draw.text((x+12,y+7),p.stem,fill="black",font=font)
    sheet.paste(im,(x+(W-im.width)//2,y+45))
sheet.save(D/"review_preview.jpg",quality=80,optimize=True)
receipt=dict(version="V31-R52-05",blocks=len(b),equations=66,chapters={x["id"]:len(x["blocks"]) for x in ch},figures_replaced_or_added=new_fig,figure_count=sum(bool(x.get("figure_asset")) for x in b),table_count=sum(x["kind"]=="table" for x in b),source_sha256=sha(M),scope="structure, numbering, source and plot file checks only; no new Abaqus, no final Word/PDF/PPT rendering")
(D/"verification.json").write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding="utf8")
print("PASS",len(b),"blocks,",len(new_fig),"new or updated figures, sequential captions, 66 equations")
