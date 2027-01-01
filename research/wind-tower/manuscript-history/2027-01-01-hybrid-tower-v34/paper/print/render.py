"""Generate a high-resolution Writer proof. Uses a runtime-specific profile in the chosen work folder."""
from pathlib import Path as P
import os,subprocess,sys,shutil,json
root=P(__file__).resolve().parents[2]
inp=root/'release/Thesis.docx'
work=P(sys.argv[1]).resolve()
work.mkdir(parents=True,exist_ok=True)
opt={'UseLosslessCompression':{'type':'boolean','value':'true'},'ReduceImageResolution':{'type':'boolean','value':'false'},'ExportBookmarks':{'type':'boolean','value':'true'},'UseTaggedPDF':{'type':'boolean','value':'false'}}
args=[shutil.which('soffice.com') or shutil.which('soffice'),'-env:UserInstallation='+(work/'lo').as_uri(),'--headless','--norestore','--nolockcheck','--convert-to','pdf:writer_pdf_Export:'+json.dumps(opt,separators=(',',':')),'--outdir',str(work),str(inp)]
assert args[0] and inp.exists()
subprocess.run(args,check=True,timeout=330)
out=work/'Thesis.pdf';assert out.stat().st_size>1.e6 and out.stat().st_mtime>=inp.stat().st_mtime-1
shutil.copyfile(inp.with_suffix('.headings.json'),out.with_suffix('.headings.json'))
print(out.name,out.stat().st_size)
subprocess.run([sys.executable,'-B','-X','utf8',str(P(__file__).with_name('examine.py')),str(out)],check=True)
