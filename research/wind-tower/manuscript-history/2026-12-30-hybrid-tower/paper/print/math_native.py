"""Convert the manuscript TeX to native editable Word equations via Pandoc."""
from pathlib import Path as P
import subprocess as sp, shutil, sys, io, json, zipfile, hashlib, re, csv
from lxml import etree as X
from docx import Document
from docx.shared import Pt, Mm
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.text import WD_TAB_ALIGNMENT as Align
from copy import deepcopy as cp
M='{http://schemas.openxmlformats.org/officeDocument/2006/math}'
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
def convert(latex):
    src='\n\n'.join('$'+s+'$' for s in latex)
    src=re.sub(r'\\rm\s+([A-Za-z]+)',r'\\mathrm{\1}',src)
    p=sp.run([shutil.which('pandoc'),'-f','markdown+tex_math_dollars','-t','docx','-o','-'],input=src.encode('utf8'),capture_output=True,check=False)
    if p.stderr:print(p.stderr.decode()[:1600])
    p.check_returncode()
    with zipfile.ZipFile(io.BytesIO(p.stdout)) as z: d=X.fromstring(z.read('word/document.xml'))
    eq=d.findall('.//'+M+'oMath')
    if len(eq)!=len(latex):
        raise RuntimeError((len(eq),len(latex),[e.text[:180] for e in d.iter(W+'t')if e.text][:4]))
    for s,e in zip(latex,eq):
        if r'\|' not in s:continue
        keep_parallel=0
        for part in e.iter():
            if part.tag in [M+'begChr',M+'endChr'] and part.get(M+'val')=='∥':
                part.set(M+'val','‖')
            if part.tag==M+'t' and part.text and '∥' in part.text:
                if r'\parallel' in s and any(z.tag==M+'sub' for z in part.iterancestors()):keep_parallel+=1
                else:part.text=part.text.replace('∥','‖')
        assert s.count(r'\parallel')==keep_parallel,(s,keep_parallel)
    return [cp(e) for e in eq]
def sized(obj,sz):
    obj=cp(obj)
    for mr in obj.iter(M+'r'):
        pr=mr.find(W+'rPr')
        if pr is None:
            pr=X.Element(W+'rPr')
            mr.insert(0 if mr.find(M+'rPr') is None else 1,pr)
        for tag,val in [('sz',str(round(sz*2))),('szCs',str(round(sz*2)))]:
            child=pr.find(W+tag)
            if child is None:child=X.SubElement(pr,W+tag)
            child.set(W+'val',val)
        fonts=X.Element(W+'rFonts');pr.insert(0,fonts)
        for att in ['ascii','hAnsi']:fonts.set(W+att,'Cambria Math')
    return obj
def build(d,math,label,sz=11,center=73,right=145.6,proof=False):
    p=d.add_paragraph()
    f=p.paragraph_format;f.first_line_indent=Pt(0);f.keep_together=True;f.widow_control=True;f.alignment=0
    f.space_before=Pt(6 if proof else 4);f.space_after=Pt(6 if proof else 4)
    f.line_spacing=1.18 if proof else 1.10
    f.tab_stops.add_tab_stop(Mm(center),Align.CENTER)
    f.tab_stops.add_tab_stop(Mm(right),Align.RIGHT)
    p.add_run('\t');p._p.append(sized(math,sz))
    r=p.add_run('\t('+label+')');r.font.name='Times New Roman';r.font.size=Pt(10.5)
    return p
