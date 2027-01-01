"""Collect a page cache and diagnostics from the rendered anonymous thesis."""
import fitz,json,re,sys,collections,unicodedata,csv,os
from pathlib import Path as P
src=P(sys.argv[1]);aux=P(sys.argv[2]) if len(sys.argv)>2 else src.with_suffix('')
aux.parent.mkdir(exist_ok=True,parents=True)
def path(t):return aux.parent/(aux.name+t)
def out(t,v):path(t).write_text(json.dumps(v,ensure_ascii=False,indent=1),'utf8')
def squash(t):return re.sub(r'\s+','',unicodedata.normalize('NFKC',t))
doc=fitz.open(src)
heads=json.loads(path('.headings.json').read_text('utf8'))
toc=doc.get_toc()
m=json.load(open(P(__file__).resolve().parents[2]/'source'/'manuscript.json'))
B=[b for c in m['chapters'][1:] for b in c['blocks']]
assert len(toc)==len(heads),(len(toc),len(heads))
assert all(l==n and squash(t)==squash(a) for (k,l,t),(n,a,p) in zip(heads,toc)),[(t,a) for (k,l,t),(n,a,p) in zip(heads,toc)if l!=n or squash(t)!=squash(a)][:3]
ofs=toc[0][2]-1
pgmap={k:p-ofs for (k,l,t),(n,a,p) in zip(heads,toc)}
out('.pages.json',pgmap)
counts=collections.Counter();rs=[];issues=collections.defaultdict(list);eqs={};figs={};tabs={}
nm={'fig':{},'tab':{},'eq':{}}
row_locations={};contents=[];fulltexts=[];glyph=set();sumlinks=0;seenfields=0
for p in doc:
    n=p.number+1
    obj=p.get_text('dict',flags=fitz.TEXT_PRESERVE_LIGATURES|fitz.TEXT_PRESERVE_WHITESPACE)
    rawlines=[(l['bbox'],''.join(z['text']for z in l['spans']))for b in obj['blocks']for l in b.get('lines',[])]
    lines=[(list(b),tx)for b,tx in rawlines if b[1]>89 and b[3]<755 and tx.strip()]
    txt='\n'.join(s for _,s in lines)
    fulltexts.append(txt)
    images=[i['bbox'] for i in p.get_image_info()]
    if n>1 and (len([1 for b,t in rawlines if '硕士学位论文' in t])<1):issues['head'].append(n)
    if n>ofs:
        folio=[t.strip()for b,t in rawlines if b[1]>755]
        if str(n-ofs) not in folio:issues['page'].append([n,folio])
    elif n>1:
        contents.append(txt)
    for ch in ('\ufffd','\u25a1','Error!','错误!','错误！','#REF!','未定义书签','Reference source not found','\\\\'):
        if ch in txt:issues['missing'].append([n,ch])
    for bbox,s in lines:
        hang=bbox[2]<=517 and s.rstrip().endswith(('。','，','、'))
        if bbox[0]<88 or (bbox[2]>507.5 and not hang):
            # Account for trailing spaces emitted by Writer. Reject visible outliers.
            raw=p.get_text('rawdict',flags=3)
            segs=[l for bl in raw['blocks'] for l in bl.get('lines',[]) if abs(l['bbox'][1]-bbox[1])<.2 and abs(l['bbox'][0]-bbox[0])<.3]
            chars=[a for l in segs for sp in l['spans'] for a in sp['chars'] if a['c'].strip()]
            edge=max([a['bbox'][2]for a in chars]or[bbox[2]])
            if bbox[0]<88 or edge>507.5:issues['margin'].append([n,round(bbox[0],1),round(edge,1),s[:32]])
        if n<=ofs:continue
        for b in images:
            if (fitz.Rect(bbox)&fitz.Rect(b)).get_area()>16:issues['imageOverlap'].append([n,s[:26]])
        st=squash(s)
        y=round(bbox[1],2)
        if bbox[0]>434:
            mm=re.fullmatch(r'\((\d+-\d+)\)',st)
            if mm:
                eqs[mm[1]]=[n,y]
                nm['eq'][mm[1]]=n
                if bbox[2]<493:issues['leftEq'].append([n,st,round(bbox[2],1)])
        mm=re.match(r'(Fig\.|Table)(\d+-\d+)',st)
        if mm:
            kind='fig' if mm[1]=='Fig.' else 'tab'
            nm[kind][mm[2]]=n
            (figs if kind=='fig' else tabs)[mm[2]]=[n,y]
    boxes=[b for b,t in lines]+images
    last=max([r[3] for r in boxes]+[0])
    row_locations[n]=lines
    heads_here=' | '.join(a for l,a,z in toc if z==n)
    if n>ofs and last<520:issues['short'].append([n,round(last),txt[:15].replace('\n',' '),txt[-16:].replace('\n',' ')])
    if n>ofs and txt.startswith(('注　','注：','注 ')):issues['leadingNote'].append(n)
    if n>ofs and abs(len([i for i,(pg,y) in figs.items() if pg==n])-len(images)):issues['captionImage'].append([n,len(images)])
    if not lines and not images:issues['blank'].append(n)
    if n>ofs and len(txt)<180 and not images:issues['sparse'].append([n,txt[:18]])
    if '--links' in sys.argv:
        for a in p.get_links():
            counts[str(a['kind'])]+=1
            if a['kind']==1 and not (0<=a.get('page',-1)<len(doc)):issues['broken'].append(n)
    rs.append([n,n-ofs,len(txt.strip()),len(lines),len(images),round(last),heads_here,txt[:32].replace('\n',' '),txt[-32:].replace('\n',' ')])
out('.locations.json',row_locations);out('.numbers.json',nm)
path('.txt').write_text('\n'.join('## Page '+str(i+1)+'\n'+t for i,t in enumerate(fulltexts)),'utf8')
with open(path('.index.csv'),'w',encoding='utf-8-sig')as fd:
    w=csv.writer(fd);w.writerow(['pdf','folio','chars','lines','images','floor','heads','first','last']);w.writerows(rs)
for b in B:
    kind=b['kind']
    if b.get('equation_latex'):k,num='eq',b['equation_label']
    elif kind in ('figure','caption'):
        k='fig' if kind=='figure' else 'tab';num=b['text'].split('　')[0][1:]
    else:continue
    if num not in nm[k]:issues['missingTag'].append([k,num])
# Verify each cached number against its actual heading. A loose match still requires dot leaders.
cn=squash(''.join(contents))
for (id,l,tx),(lev,txt,v)in zip(heads,toc):
    if not re.search(re.escape(squash(tx))+r'[.·…]{2,}'+str(v-ofs)+r'(?!\d{3})',cn):
        issues['contents'].append([id,v-ofs,tx[:20]])
out('.issues.json',issues)
print('Report',src,len(doc),'pages',len(toc),'toc',len(eqs),'eq',len(figs),'fig',len(tabs),'tbl','links',dict(counts))
for k,v in issues.items():print(k,len(v),str(v[:4])[:280])
