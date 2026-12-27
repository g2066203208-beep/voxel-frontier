"""Produce native, editable OMML with a source-level regression against the December 19 copy."""
from pathlib import Path as P
import subprocess as sp, pypandoc, sys, io, json, zipfile, hashlib, re, csv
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
    p=sp.run([pypandoc.get_pandoc_path(),'-f','markdown+tex_math_dollars','-t','docx','-o','-'],input=src.encode('utf8'),capture_output=True,check=False)
    if p.stderr:print(p.stderr.decode()[:1600])
    p.check_returncode()
    with zipfile.ZipFile(io.BytesIO(p.stdout)) as z: d=X.fromstring(z.read('word/document.xml'))
    eq=d.findall('.//'+M+'oMath')
    if len(eq)!=len(latex):
        raise RuntimeError((len(eq),len(latex),[e.text[:180] for e in d.iter(W+'t')if e.text][:4]))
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
def native():
    q=json.loads(P('legacy66.json').read_text(encoding='utf-8'));assert len(q)==66
    nxt=P('../advisory_audit_20261227/evidence/cloud-completion-20261223/paper/v17/manuscript-advisor-v31.json')
    if nxt.is_file():
        n=json.loads(nxt.read_text(encoding='utf-8'))
        cur={b['equation_latex']:b['equation_label'] for c in n['chapters'] for b in c['blocks'] if b.get('equation_latex')}
        assert len(cur)==65 and [i for i,l,x in q if x not in cur]==['b0535']
        with P('equation_crosswalk.csv').open('w',encoding='utf8',newline='') as out:
            w=csv.writer(out);w.writerow(['source_id','v05','v17','LaTeX_SHA256'])
            for i,l,x in q:w.writerow([i,l,cur.get(x,'withdrawn'),hashlib.sha256(x.encode()).hexdigest()])
    eq=convert([z[2] for z in q])
    d=Document();s=d.sections[0];s.page_width=Mm(210);s.page_height=Mm(297);s.left_margin=s.right_margin=Mm(32);s.top_margin=s.bottom_margin=Mm(35)
    for j,((ident,label,tex),m) in enumerate(zip(q,eq)):
        if j%11==0:
            p=d.add_paragraph()
            p.paragraph_format.page_break_before=j>0
            r=p.add_run('V31-R52-05    /    ORIGINAL EQUATIONS    /    PROOF %02d'% (j//11+1));r.font.name='Times New Roman';r.font.size=Pt(11)
        build(d,m,label,10.5 if len(tex)>103 else 11,proof=True)
    d.save('legacy_proof.docx')
if __name__=='__main__': native()
