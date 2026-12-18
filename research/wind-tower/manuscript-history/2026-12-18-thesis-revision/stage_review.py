"""Stage exact archived figure bytes and new plots for V31-R52-05 Word preview.
Execute from repository root: python .../stage_review.py <empty work directory>
The archived 114-page delivery remains unchanged.
"""
from pathlib import Path
from docx import Document
from docx.oxml.ns import qn
import hashlib,json,sys,subprocess,shutil
P=Path
ROOT=P.cwd()
BASE="258cdf03550983c912bf689546de94f953c93848"
M=ROOT/"public/thesis-studio/editor-data/manuscript-advisor-v31.json"
OLD=ROOT/"research/wind-tower/manuscript-history/2026-12-18-followup"
NEW=ROOT/"research/wind-tower/manuscript-history/2026-12-18-thesis-revision"
dest=P(sys.argv[1]).resolve()
dest.mkdir(parents=True,exist_ok=True)
assert not any(dest.iterdir()),"Use independent empty staging directory"
def sha(p):return hashlib.sha256(P(p).read_bytes()).hexdigest()
orig_bytes=subprocess.check_output(["git","show",BASE+":public/thesis-studio/editor-data/manuscript-advisor-v31.json"])
orig=json.loads(orig_bytes)
new=json.loads(M.read_bytes());assert new["online_revision"]["version"]=="V31-R52-05"
base_doc=OLD/"deliver/Thesis.docx"
meta=json.loads((OLD/"document/verification.json").read_text())["files"]["Thesis.docx"]
assert sha(base_doc)==meta["sha256"] and base_doc.stat().st_size==meta["size"]
orig_fig=[b for c in orig["chapters"] for b in c["blocks"] if b.get("figure_asset")]
doc=Document(base_doc);assert len(orig_fig)==len(doc.inline_shapes)==77
old_map={}
for b,pic in zip(orig_fig,doc.inline_shapes):
    p=pic._inline.graphic.graphicData.pic
    blob=doc.part.related_parts[p.blipFill.blip.get(qn("r:embed"))].blob
    old_map[b["id"]]=(b,blob)
(dest/"publish").mkdir();(dest/"rendered").mkdir()
shutil.copyfile(M,dest/"publish/manuscript-advisor-v31.json")
figures={}
for b in [b for c in new["chapters"] for b in c["blocks"] if b.get("figure_asset")]:
    i=b["id"];p=dest/"rendered"/(i+".png")
    if i=="ch1-integrated-20261206-012":
        assert b["figure_asset"]==old_map[i][0]["figure_asset"]
        p=dest/"images/journal-pages/dong2025/page-004.jpg";p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(old_map[i][1]);kind="original embedded cited figure, original crop reapplied by typesetter"
    elif i in old_map and b["figure_asset"]==old_map[i][0]["figure_asset"]:
        p.write_bytes(old_map[i][1]);kind="original embedded figure bytes"
    else:
        asset=ROOT/"public/thesis-studio"/b["figure_asset"].lstrip("./")
        assert asset.is_file() and "/V31-R52-05/" in str(asset)
        shutil.copyfile(asset,p);kind="new verified plotted or original Viewer composite"
    figures[i]={"sha256":sha(p),"origin":kind,"asset":b["figure_asset"]}
assert len(figures)==84
(dest/"staging_receipt.json").write_text(json.dumps(dict(base_doc_sha256=sha(base_doc),source_sha256=sha(M),figure_count=len(figures),figures=figures),ensure_ascii=False,indent=2),encoding="utf8")
print("PASS staged",len(figures),"figures from original Word bytes and verified R52-05 plots")
