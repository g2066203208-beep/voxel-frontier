"""Set display equations and data graphics as vector objects in a LibreOffice PDF.
The DOCX remains editable. Fails closed on an unfamiliar page layout.
Usage: python3 paper/print/press.py book-lo.pdf book.pdf [--work PATH]
Dependencies: PyMuPDF, XeLaTeX, preview, Latin Modern, Inkscape 1.4.
"""
from pathlib import Path as P
import sys,json,re,hashlib,subprocess as sp,concurrent.futures as cf,argparse,os,statistics
import fitz
root=P(__file__).resolve().parents[2]
src=root/'source'
m=json.load(open(src/'manuscript.json',encoding='utf8'))
allb=[b for ch in m['chapters']for b in ch['blocks']]
eqs=[b for b in allb if b.get('equation_latex')]
figs=[b for b in allb if b['kind']=='figure']
clip=re.compile(rb'Q q ([-0-9.]+) ([-0-9.]+) ([0-9.]+) ([0-9.]+) re\nW\* n')
blank=re.compile(rb'Q q 0 [0-9.]+ 595.27[0-9] 841.8[0-9]+ re\nW\* n')
def equations(dest):
    pre=r'''\documentclass[12pt]{article}
\usepackage[no-math]{fontspec}
\usepackage{amsmath,lmodern}
\usepackage{unicode-math}
\setmathfont{Latin Modern Math}
\newfontfamily\CNS{Noto Serif CJK SC}
\usepackage[active,tightpage,xetex]{preview}
\setlength\PreviewBorder{0.5pt}
\begin{document}
'''
    out=[]
    for b in eqs:
        tex=b['equation_latex']
        # Accept mathematical input from the manuscript only.
        if re.search(r'\\(?:input|include|read|open|write|csname|catcode|special|directlua|def|file|immediate|usepackage|documentclass|loop|let)\b',tex):
            raise ValueError(b['equation_label'])
        tex=tex.replace(r'\text{或}',r'\text{\CNS 或}')
        tex=tex.replace(r'\mathbf',r'\symbfup').replace(r'\boldsymbol',r'\symbfit')
        out.append(r'\begin{preview}'+'\n'+r'$\displaystyle '+tex+r'$'+'\n'+r'\end{preview}')
    code=pre+'\n'.join(out)+'\n'+r'\end{document}'+'\n'
    file=dest/'typeset.tex'
    if not file.exists()or file.read_text('utf8')!=code or not (dest/'typeset.pdf').exists():
        file.write_text(code,'utf8')
        proc=sp.run(['xelatex','-halt-on-error','-no-shell-escape','-interaction=nonstopmode','typeset.tex'],cwd=dest,capture_output=True)
        (dest/'latex-run.txt').write_bytes(proc.stdout+proc.stderr)
        if proc.returncode or b'Missing character' in proc.stdout:raise RuntimeError(proc.stdout[-1100:])
    doc=fitz.open(dest/'typeset.pdf')
    assert len(doc)==len(eqs)==104
    return doc
def vectorize(item):
    svg,target=item
    if target.exists()and target.stat().st_mtime>svg.stat().st_mtime:return
    if re.search(rb'((?<!xmlns:)href="(?!#|data:)|<script|<!ENTITY)',svg.read_bytes()):raise RuntimeError(svg)
    z=sp.run(['inkscape',str(svg),'--export-area-page','--export-type=pdf','--export-filename='+str(target)],capture_output=True)
    if z.returncode!=0 or not target.exists():raise RuntimeError((svg,z.stderr[-240:]))
def graph_source(b):
    return src/'vector'/(P(b['figure_asset']).stem+'.svg')
def graph_files(dest):
    items=[(graph_source(b),dest/(graph_source(b).stem+'.pdf')) for b in figs if graph_source(b).is_file()]
    with cf.ThreadPoolExecutor(max_workers=3)as pool:list(pool.map(vectorize,items))
    assert len(items)==26,len(items)
    return {x.stem:fitz.open(y) for x,y in items}
def layout(filename,final,dest,vec=True):
    dest.mkdir(exist_ok=True,parents=True)
    math=equations(dest)
    graphs=graph_files(dest) if vec else {}
    doc=fitz.open(filename)
    assert doc.is_pdf and len(figs)==54 and len(doc.get_toc())==123
    print('Objects',len(graphs),len(math),flush=True)
    ct=0; im=0; gv=0; track=[]
    for p in doc:
        height=p.rect.height
        data=p.read_contents();req=[]
        clips=list(clip.finditer(data))
        for i,k in enumerate(clips):
            x,y,w,h=map(float,k.groups())
            original=fitz.Rect(x,height-y-h,x+w,height-y)
            kind=None
            if 115<x<297 and h>=10 and abs(x+w/2-294.8)<1.6:
                assert i+1<len(clips)
                tx=eqs[ct]['equation_label']
                # The equation number must be on the same line and remain outside the replacement.
                assert '('+tx+')' in re.sub(r'\s','',p.get_text(clip=fitz.Rect(444,original.y0-10,508,original.y1+10))),(p.number,tx)
                kind='math';source=math;idx=ct;ct+=1
                natural=source[idx].rect
                scale=min(.989,344.5/natural.width,(h+7.5)/natural.height)
                if scale<.74:print('Inspect math scale',tx,scale,w,h,natural,flush=True)
                assert scale>=.56,(tx,scale)
                dw=natural.width*scale/2;dh=natural.height*scale/2
                cx=x+w/2;cy=height-y-h/2
                rect=fitz.Rect(cx-dw,cy-dh,cx+dw,cy+dh)
            elif i+1<len(clips) and b' Do' in data[k.end():clips[i+1].start()] and p.number:
                b=figs[im];im+=1
                tx=b['text'].split('　')[0][1:]
                name=graph_source(b).stem
                if name not in graphs:continue
                source=graphs[name];idx=0;gv+=1;kind='plot'
                natural=source[idx].rect;rect=original
                assert abs(natural.width/natural.height*w**-1*h-1)<.004,(tx,natural,rect)
                scale=rect.width/natural.width
            else:continue
            stop=clips[i+1].start()
            assert blank.match(data,stop),(tx,data[stop:stop+90])
            scope=data[k.end():stop]
            assert len(re.findall(rb'\bq\b',scope))==len(re.findall(rb'\bQ\b',scope))
            if kind=='plot':assert b'BT' not in scope and scope.count(b' Do')==1
            else:assert b' Do'not in scope
            track.append(dict(type=kind,number=tx,page=p.number+1,rect=list(rect),original=list(original),scale=scale))
            req.append((k.start(),stop,rect,source,idx))
        if req:
            for start,end,rect,source,idx in req[::-1]:data=data[:start]+data[end:]
            streams=p.get_contents()
            assert len(streams)==1
            doc.update_stream(streams[0],data)
            for start,end,rect,source,idx in req:
                p.show_pdf_page(rect,source,idx,keep_proportion=True)
    print('Checked',ct,im,gv,flush=True)
    assert (ct,im,gv)==(104,54,len(graphs))
    doc.set_metadata(dict(title=m['title'],subject='硕士专业学位论文（学术校阅稿）',keywords='混合塔筒，风与地震荷载，动力响应，峰值误差，过渡法兰',creator='LibreOffice Writer, XeLaTeX and Inkscape',creationDate="D:20261230000000Z",modDate="D:20261230000000Z"))
    # Shared image resource dictionaries of LibreOffice can be retained harmlessly.
    # Deflate all new vector streams. Preserve hyperlinks and outlines.
    dest.joinpath(final.stem+'.layout.json').write_text(json.dumps(track,ensure_ascii=False,indent=1),'utf8')
    doc.save(final,garbage=4,deflate=True,deflate_images=True,deflate_fonts=True,use_objstms=1)
    with fitz.open(final)as out:
        assert len(out)==len(doc) and out.get_toc()==doc.get_toc()
    print('PDF bytes',final.stat().st_size,flush=True)
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('lo',type=P);ap.add_argument('pdf',type=P)
    ap.add_argument('--work',type=P,default=root/'checks/typesetting')
    ap.add_argument('--raster-plots',action='store_true')
    args=ap.parse_args();layout(args.lo,args.pdf,args.work.resolve(),not args.raster_plots)
