from zipfile import ZipFile
from pathlib import Path
from hashlib import sha256
import json,sys,xml.etree.ElementTree as ET
def main():
    path=Path(sys.argv[1])
    h=sha256(path.read_bytes()).hexdigest()
    root=Path(__file__).resolve().parent
    receipt=json.loads((root/'qa_final.json').read_text(encoding='utf8'))
    if '--original' in sys.argv: assert h==receipt['finalSha256']
    print('SHA256',h)
    with ZipFile(path) as z:
        assert z.testzip() is None
        assets=['v11-mesh','route','r57-prestress-anchorage-detail','R57_observations','R4_modes','wind_native','b0354','ir120_height','flange_viewer_pair','flange_time','joint_viewer']
        assert len([i for i in z.namelist() if i.startswith('ppt/slides/slide') and i.endswith('.xml')])==15
        count=0
        for i in range(1,16):
            s=ET.fromstring(z.read('ppt/slides/slide%d.xml'%i))
            txt=lambda t: ''.join(x.text or '' for x in t.findall('.//{*}t'))
            notes=txt(ET.fromstring(z.read('ppt/notesSlides/notesSlide%d.xml'%i)))
            assert 'Sources' in notes and 'Notes' in notes
            assert not any(w in txt(s)+notes for w in ['Q420N','V31-R52-04','V31-R52-06'])
            table=i in [8,9,10,13]
            assert len(s.findall('.//{*}tbl'))==int(table) and len(s.findall('.//{*}pic'))==int(not table)
            title=txt(s.find('.//{*}sp'))
            label='原生表格'
            if not table:
                count+=1
                img=z.read('ppt/media/image'+(str(count) if count>1 else '')+'.png')
                label=assets[count-1]+'.png'
                if '--extract' in sys.argv:
                    dest=Path('assets')/label
                    dest.parent.mkdir(exist_ok=True)
                    if dest.exists(): assert dest.read_bytes()==img
                    else: dest.write_bytes(img)
                label+=' '+sha256(img).hexdigest()
            print(i,title,label)
if __name__=='__main__': main()

