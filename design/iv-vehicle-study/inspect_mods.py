"""Author-published mod download and asset inspection. Does not run Java/JAR code.
Reference copies are study-only, never part of the original vehicle release.
"""
from pathlib import Path
import requests,json,hashlib,zipfile,collections,io,re,datetime
from PIL import Image,ImageDraw
R=Path('iv-reference-study');R.mkdir(exist_ok=True)
S=requests.Session();S.headers['User-Agent']='IVAssetStructureStudy/1.0 (personal model research; https://github.com/g2066203208-beep/voxel-frontier)'
def get(url):
    q=S.get(url,timeout=120);q.raise_for_status();return q
projects=['immersive-vehicles','immersive-vehicles-official-content-pack','immersive-vehicles-official-automobile-pack']
reports=[];texpreviews=[]
for slug in projects:
    d=R/slug;d.mkdir(exist_ok=True)
    project=get('https://api.modrinth.com/v2/project/'+slug).json()
    versions=get('https://api.modrinth.com/v2/project/'+project['id']+'/version').json()
    eligible=[v for v in versions if '1.20.1' in v['game_versions'] and v['version_type']=='release' and v['date_published'][:10]<='2026-12-17']
    if not eligible:eligible=[v for v in versions if v['date_published'][:10]<='2026-12-17']
    version=max(eligible,key=lambda v:v['date_published'])
    f=next((x for x in version['files'] if x.get('primary')),version['files'][0])
    assert f['size']<250_000_000
    raw=get(f['url']).content
    assert len(raw)==f['size']
    for alg,value in f['hashes'].items():assert hashlib.new(alg,raw).hexdigest()==value
    (d/f['filename']).write_bytes(raw)
    (d/'project.json').write_text(json.dumps(project,ensure_ascii=False,indent=2))
    (d/'version.json').write_text(json.dumps(version,ensure_ascii=False,indent=2))
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        assert z.testzip() is None
        entries=z.infolist();inventory=[{'path':x.filename,'bytes':x.file_size,'crc32':format(x.CRC,'08x')} for x in entries]
        (d/'jar_inventory.json').write_text(json.dumps(inventory,indent=2))
        names=z.namelist();counts=collections.Counter(Path(n).suffix.lower() for n in names if not n.endswith('/'))
        models=[n for n in names if n.lower().endswith(('.obj','.json')) and re.search(r'models|jsondefs',n)]
        objpaths=[n for n in names if n.lower().endswith('.obj')]
        preferred=[n for n in objpaths if re.search(r'(scout|mustang|escargot|camaro|merc|jeep)',n,re.I) and not re.search(r'item|wheel|engine',n,re.I)]
        if not preferred:preferred=[n for n in objpaths if '/vehicles/' in n][:3]
        selected=preferred[:6]
        model_reports=[]
        for name in selected:
            data=z.read(name);dest=d/'extracted'/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
            s=data.decode('utf8',errors='replace');lines=s.splitlines();vertices=[];groups=[];faces=0;triangles=0;uvs=0
            for line in lines:
                if line.startswith('v '):vertices.append([float(x) for x in line.split()[1:4]])
                elif line.startswith(('o ','g ')):groups.append(line[2:].strip())
                elif line.startswith('vt '):uvs+=1
                elif line.startswith('f '):faces+=1;triangles+=len(line.split())-3
            bounds=None
            if vertices:bounds={'min':[min(v[i] for v in vertices) for i in range(3)],'max':[max(v[i] for v in vertices) for i in range(3)]}
            stem=Path(name).stem
            related=[n for n in names if n.lower().endswith(('.png','.json','.mtl')) and stem.lower() in Path(n).stem.lower()]
            # Preserve representative original texture and definition, not whole texture libraries.
            related_png=[n for n in related if n.lower().endswith('.png')]
            related_other=[n for n in related if not n.lower().endswith('.png')]
            selected_related=related_other[:8]+related_png[:4]
            texture_info=[]
            for n in selected_related:
                b=z.read(n);dest=d/'extracted'/n;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b)
                if n.lower().endswith('.png'):
                    image=Image.open(io.BytesIO(b));texture_info.append({'path':n,'size':list(image.size),'mode':image.mode})
                    texpreviews.append((slug+'/'+Path(n).name,image.convert('RGBA')))
            model_reports.append({'path':name,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'vertices':len(vertices),'faces':faces,'triangles':triangles,'uv_count':uvs,'object_names':groups,'bounds':bounds,'related_files':selected_related,'textures':texture_info})
        report={'project':slug,'project_id':project['id'],'license':project['license'],'source_url':project.get('source_url'),'version_id':version['id'],'version_number':version['version_number'],'date_published':version['date_published'],'game_versions':version['game_versions'],'loaders':version['loaders'],'filename':f['filename'],'download_url':f['url'],'jar_bytes':len(raw),'jar_sha256':hashlib.sha256(raw).hexdigest(),'file_count':len(names),'extension_counts':dict(counts),'all_obj_paths':objpaths,'selected_models':model_reports,'jar_executed':False}
        reports.append(report)
        print('ACTUAL_PACKAGE',json.dumps({k:v for k,v in report.items() if k not in ['all_obj_paths','selected_models']},ensure_ascii=False),flush=True)
        for m in model_reports:print('ACTUAL_MODEL',json.dumps(m,ensure_ascii=False),flush=True)
(R/'inspection.json').write_text(json.dumps(reports,ensure_ascii=False,indent=2))
# Read official pack-author documentation and license for actual conventions.
for name,url in {
 'wiki-home.md':'https://raw.githubusercontent.com/wiki/DonBruce64/MinecraftTransportSimulator/Home.md',
 'wiki-basics.md':'https://raw.githubusercontent.com/wiki/DonBruce64/MinecraftTransportSimulator/The-Absolute-Basics.md',
 'core-license.md':'https://raw.githubusercontent.com/DonBruce64/MinecraftTransportSimulator/master/LICENCE.md',
 'pack-readme.md':'https://raw.githubusercontent.com/DonBruce64/MTSOfficialPack/master/README.md',
 'pack-license.md':'https://raw.githubusercontent.com/DonBruce64/MTSOfficialPack/master/LICENSE.md',
}.items():
    try:(R/name).write_text(get(url).text)
    except requests.RequestException as e:(R/(name+'.error.txt')).write_text(str(e))
if texpreviews:
    n=min(12,len(texpreviews));W=1100;cw=550;ch=340
    sheet=Image.new('RGB',(W,((n+1)//2)*ch),(35,39,45));draw=ImageDraw.Draw(sheet)
    for i,(label,img) in enumerate(texpreviews[:n]):
        x=(i%2)*cw;y=(i//2)*ch
        draw.text((x+14,y+12),label,fill=(235,235,235))
        scale=min((cw-28)/img.width,(ch-50)/img.height)
        size=(max(1,int(img.width*scale)),max(1,int(img.height*scale)))
        im=img.resize(size,Image.Resampling.NEAREST)
        bg=Image.new('RGB',size,(100,105,110));bg.paste(im,mask=im.getchannel('A'))
        sheet.paste(bg,(x+14,y+40))
    sheet.save(R/'reference_texture_contact_sheet.png')
(R/'STUDY_ONLY.txt').write_text('Original downloaded mods and extracted examples remain the property of their authors. These are temporary personal study copies, not original assets and not to be committed into an original vehicle pack. New car mesh and painted atlas must be created independently. Downloads only; no JAR execution.\n')
print('INSPECTION_COMPLETE',len(reports),'packages',sum(len(r['selected_models']) for r in reports),'model samples')
