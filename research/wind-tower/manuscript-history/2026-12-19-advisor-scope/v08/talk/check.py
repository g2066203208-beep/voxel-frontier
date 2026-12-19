import hashlib,json,sys
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as et
from PIL import Image
src=Path(sys.argv[1])
dest=Path('final')
p=dest/'Advisor.pptx'
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
qa=json.loads(Path('_stage8/qa_final.json').read_text('utf8'))
assert qa['finalSha256']==sha(p)
receipt={key:qa[key] for key in ['finalSha256','byteCount','packageIntegrity','presentationLayout']}
receipt['source']=sha(src)
receipt['tableEditTests']=json.loads(Path('after/edit-test.json').read_text())
old,new=[json.loads(Path(key+'/inspect.json').read_text('utf8')) for key in ('before','after')]
assert len(old)==len(new)==15
receipt['titleUnchanged']=False
receipt['sameFigures']={}
receipt['changedSlides']=[]
pageinfo=[]
sheet=Image.new('RGB',(1620,1530),'#DFE5E9')
with ZipFile(p) as z, ZipFile(src) as org:
    assert z.testzip()==None
    get=lambda x,i:et.fromstring(x.read('ppt/slides/slide%d.xml'%i))
    title=lambda x:et.tostring(get(x,1).find('.//{*}sp'))
    assert title(z)==title(org)
    receipt['titleUnchanged']=True
    m=[i for i in z.namelist() if i.startswith('ppt/media/')]
    assert len(m)==11
    for i in m:
        assert z.read(i)==org.read(i)
        receipt['sameFigures'][i]=hashlib.sha256(z.read(i)).hexdigest()
    for n,(a,b) in enumerate(zip(old,new),1):
        get1=lambda data,kind:[v['text'] for v in data['elements'] if v['kind']==kind]
        assert get1(a,'table')==get1(b,'table')
        if get1(a,'textbox')!=get1(b,'textbox'):receipt['changedSlides'].append(n)
        assert [v['position'] for v in a['elements']]==[v['position'] for v in b['elements']]
        txt=b['notes']['text']
        assert 'Notes\n' in txt and '\n\n\nSources\n' in txt and txt.split('\n')[1] in (dest/'TALK.md').read_text('utf8')
        sn=et.fromstring(z.read('ppt/notesSlides/notesSlide%d.xml'%n))
        assert len(sn.findall('.//{*}buChar'))>=2
        for para in sn.findall('.//{*}p'):
            if ''.join(t.text or '' for t in para.findall('.//{*}t')) in ['Notes','Sources']:
                assert para.find('.//{*}rPr').get('b')=='1'
        prefix=''.join(get1(b,'textbox')[0].splitlines())
        pageinfo.append(str(n)+' '+prefix+' '+('原生表格' if get1(b,'table') else '原论文图'))
        im=Image.open('after/%d.png'%(n-1));im.thumbnail((534,300),Image.Resampling.LANCZOS)
        sheet.paste(im,((n-1)%3*540,(n-1)//3*306))
        if n not in receipt['changedSlides']:
            assert Path('after/%d.png'%(n-1)).read_bytes()==Path('before/%d.png'%(n-1)).read_bytes()
assert receipt['changedSlides']==[1,5,8,10,11,14]
receipt['notesComparedToScript']=15
receipt['unchangedRenderCount']=9
sheet.save(dest/'check.png')
(dest/'pages.txt').write_text('\n'.join(pageinfo)+'\n',encoding='utf8')
(dest/'qa_final.json').write_text(json.dumps(receipt,indent=2,ensure_ascii=False),encoding='utf8')
print('OK',sha(p))
