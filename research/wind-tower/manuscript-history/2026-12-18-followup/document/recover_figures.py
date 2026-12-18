"""Stage the two cited open access figures using their exact archived bytes."""
from docx import Document
from docx.oxml.ns import qn
from pathlib import Path as P
import sys,hashlib
doc=Document(sys.argv[1])
for idx,path in [(1,'images/journal-pages/dong2025/page-004.jpg'),(2,'rendered/ch1-integrated-20261206-018.png')]:
 f=P(path); f.parent.mkdir(parents=True,exist_ok=True)
 p=doc.inline_shapes[idx]._inline.graphic.graphicData.pic
 blob=doc.part.related_parts[p.blipFill.blip.get(qn('r:embed'))].blob
 print(f,hashlib.sha256(blob).hexdigest())
 if f.exists():assert f.read_bytes()==blob
 else:f.write_bytes(blob)
