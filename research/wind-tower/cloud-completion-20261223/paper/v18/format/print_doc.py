"""Read a local working copy and export with an isolated WPS Writer automation instance."""
from pathlib import Path as P
import sys,os,shutil,json,time
d=P.cwd()
assert __debug__ and d.drive.upper()=='D:' and P(os.environ['TEMP']).resolve()==d.resolve()
import win32com.client as wc,pythoncom
ref=P(sys.argv[1]).resolve()
assert ref.is_file() and ref.drive.upper()=='D:' and ref.suffix.lower()=='.docx'
dest=P(sys.argv[2]).resolve()
assert d in dest.parents and not dest.exists()
dest.parent.mkdir(exist_ok=True,parents=True)
f=dest.with_suffix('.input.docx')
assert not f.exists()
shutil.copyfile(ref,f)
pythoncom.CoInitialize()
w=wc.DispatchEx('KWPS.Application',clsctx=pythoncom.CLSCTX_LOCAL_SERVER)
print('WPS',w.Version,flush=True)
assert int(w.Documents.Count)==0
w.Visible=False
w.DisplayAlerts=0
try:
    try:w.AutomationSecurity=3
    except Exception:pass
    p=w.Documents.Open(str(f),False,True,False)
    print('Opened',p.Paragraphs.Count,flush=True)
    p.Repaginate()
    if '--info' in sys.argv:
        try:print('pages, math',p.ComputeStatistics(2),p.OMaths.Count)
        except Exception:pass
    p.ExportAsFixedFormat(str(dest),17)
    print('Exported',dest.stat().st_size,flush=True)
    p.Close(0)
finally:
    w.Quit(0)
    pythoncom.CoUninitialize()
