"""Audit the thesis-studio HTTP directory. Python 3.10+ and Pillow.

python verify_site.py BASE -o result.json
python verify_site.py BASE --all-local --readback github_readback.json
Default: 15 resources. Never contact third-party image hosts. Exit 0 on success.
"""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from http.client import HTTPException
from io import BytesIO
from pathlib import Path
from time import sleep
from urllib.error import HTTPError, URLError
from urllib.parse import quote, unquote, urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler
from xml.etree import ElementTree
import json, re, sys
from PIL import Image

SOURCE = 'editor-data/manuscript-advisor-v31.json'
NAMES = ('Thesis.docx','Thesis.pdf','Advisor.docx','Advisor.pdf','Advisor.pptx')
ROOT = 'public/thesis-studio/'
VERSION = 'V31-R52-07'

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None

def relative(path):
    p=urlsplit(path)
    if p.scheme or p.netloc or p.query or p.fragment:
        raise ValueError('not_relative')
    name=unquote(p.path).removeprefix('./')
    if not name or '\\' in name or ':' in name or any(seg in ('','.','..') for seg in name.split('/')):
        raise ValueError('invalid_path')
    return name

def check_image(payload, name, mime):
    if not mime.startswith('image/'):
        raise ValueError('image_mime')
    suffix=Path(name).suffix.lower()
    if suffix=='.svg':
        doc=ElementTree.fromstring(payload)
        if doc.tag.rsplit('}',1)[-1]!='svg' or not len(doc):
            raise ValueError('empty_svg')
        return {'format':'SVG'}
    with Image.open(BytesIO(payload)) as pic:
        if pic.format!={'.png':'PNG','.jpg':'JPEG','.jpeg':'JPEG','.webp':'WEBP'}.get(suffix):
            raise ValueError('format')
        pic.load()
        if min(pic.size)<2:
            raise ValueError('image_dimension')
        return {'format':pic.format,'size_px':list(pic.size)}

def fetch(args, task):
    path,kind,expect=task
    url=args.base.rstrip('/')+'/'+quote(relative(path),safe='/')
    large=kind=='download'
    for n in range(1,args.retries+2):
        row={'path':path,'kind':kind,'attempts':n,'ok':False}
        again=True
        try:
            req=Request(url,headers={'Accept-Encoding':'identity','User-Agent':'ThesisStudioReadback/1'})
            with build_opener(NoRedirect()).open(req, timeout=args.timeout) as response:
                row.update(http=response.status,mime=response.headers.get_content_type())
                if response.status!=200:
                    raise ValueError('unexpected_status')
                payload=bytearray()
                h=sha256()
                length=0
                while block:=response.read(256*1024):
                    length+=len(block)
                    if length>(expect['bytes'] if expect else 64*1024*1024):
                        raise ValueError('unexpected_size')
                    h.update(block)
                    if not large:
                        payload.extend(block)
                row.update(bytes=length,sha256=h.hexdigest())
                if expect and length<expect['bytes']:
                    raise EOFError
                if expect and h.hexdigest()!=expect['sha256']:
                    raise ValueError('sha256_mismatch')
                if kind=='source' and row['mime']=='text/html':
                    raise ValueError('html_for_json')
                if 'figure' in kind:
                    row.update(check_image(payload,path,row['mime']))
                row['ok']=True
                return row, payload if kind=='source' else None
        except HTTPError as error:
            row.update(http=error.code,error='http_error')
            again=error.code in (408,425,429,500,502,503,504)
            error.close()
        except (EOFError,URLError,OSError,HTTPException) as error:
            row['error']=type(error).__name__
        except Exception as error:
            # Never put private endpoints, absolute paths or exception messages into results.
            row['error']=error.args[0] if type(error) is ValueError and error.args and re.fullmatch('[a-z_0-9]+',str(error.args[0])) else type(error).__name__
            again=False
        if not again or n>args.retries:
            return row,None
        sleep(min(8,2**n))

def inventory(data, expected, records):
    checks={}
    chapters=data['chapters']
    checks['revision']=data.get('online_revision',{}).get('version')==VERSION
    checks['current_source']=data.get('publication_state',{}).get('current_text')==SOURCE
    checks['chapter_order']=[c['id'] for c in chapters]==expected['chapters']
    counts={k:0 for k in ('blocks','figures','tables','equations')}
    good=dict(figure_numbers=True,table_numbers=True,equation_numbers=True,table_rows=True,equation_content=True)
    local=[]
    mirrors={}
    sequence=[]
    by_id={v['id']:v for v in records}
    per=[]
    for c in chapters:
        blocks=c['blocks']
        seq=dict(figures=0,tables=0,equations=0)
        counts['blocks']+=len(blocks)
        ch=int(c['id']) if c['id'].isdigit() else 0
        for i,b in enumerate(blocks):
            if b.get('figure_asset'):
                seq['figures']+=1
                label=f"{ch}-{seq['figures']}"
                good['figure_numbers'] &= bool(re.match(r'^图\s*'+label+r'(?!\d)',b['text']))
                p=b['figure_asset']
                entry=by_id[b['id']]
                if p.startswith('https://'):
                    if entry['kind']!='mirror_figure':
                        raise ValueError('missing_mirror')
                    p=entry['path'].removeprefix(ROOT)
                    mirrors[label]=p
                filename=relative(p)
                local.append(filename)
                sequence.append((b['id'],ROOT+filename))
            if b['kind']=='table':
                seq['tables']+=1
                label=f"{ch}-{seq['tables']}"
                good['table_numbers'] &= bool(i and blocks[i-1]['kind']=='caption' and re.match(r'^表\s*'+label+r'(?!\d)',blocks[i-1]['text']))
                rows=b.get('rows',[])
                good['table_rows'] &= bool(len(rows)>1 and len(rows[0]) and len(set(map(len,rows)))==1)
            if b.get('equation_label') or b.get('equation_latex'):
                seq['equations']+=1
                good['equation_numbers'] &= b.get('equation_label')==f"{ch}-{seq['equations']}"
                good['equation_content'] &= bool(b.get('equation_latex','').strip())
        for k,v in seq.items():
            counts[k]+=v
        per.append({'chapter':c['id'],**seq})
    checks.update(good)
    checks['counts']=all(n==expected[k] for k,n in counts.items())
    checks['unique_local_figures']=len(set(local))==len(local)
    checks['all_figure_paths_and_ids']=sequence==[(r['id'],r['path']) for r in records]
    checks['mirror_ids']=list(mirrors)==['1-2','1-3']
    return {'counts':counts,'by_chapter':per,'checks':checks,'local_figures':len(local),
            'mirror_paths':mirrors}

def run(args):
    e=json.loads(Path(__file__).with_name('expected.json').read_bytes())
    readback=json.loads(args.readback.read_bytes()) if args.readback else e
    original={r['path']:r for r in readback['files']}
    source=original[ROOT+SOURCE]
    files={Path(k).name:v for k,v in original.items() if '/deliver/' in k}
    figures={relative(r['path'].removeprefix(ROOT)):r for r in e['figures']}
    if (len(figures)!=87 or e['version']!=VERSION or any(k not in files for k in NAMES)
        or readback['commit']!=e['commit']
        or [sum(v['kind']==t for v in figures.values()) for t in ('new_figure','mirror_figure','historical_figure')]!=[8,2,77]):
        raise ValueError('manifest')
    result={'ok':False,'version':VERSION,'reference_commit':readback['commit'],
            'reference_counts':{'git_figure_blobs':85,'print_mirror_digests':2},
            'scope':'all_local' if args.all_local else 'revision_only'}
    source_row,payload=fetch(args,(SOURCE,'source',source))
    result['source']=source_row
    if source_row['ok']:
        try:
            result['editor']=inventory(json.loads(payload),e['expected'],e['figures'])
        except (ValueError,TypeError,KeyError,IndexError,AttributeError):
            result['editor_error']='invalid_editor_data'
    tasks=[(p,v['kind'],v) for p,v in figures.items() if v['kind']!='historical_figure']
    tasks.extend((f'downloads/{VERSION}/{k}','download',files[k]) for k in NAMES)
    if args.all_local:
        tasks.extend((p,v['kind'],v) for p,v in figures.items() if v['kind']=='historical_figure')
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        rows=[r for r,_ in pool.map(lambda task:fetch(args,task),tasks)]
    result['resources']=rows
    result['summary']={'http_attempts':sum(r['attempts'] for r in [source_row]+rows),
        'downloads_verified':sum(r['ok'] and r['kind']=='download' for r in rows),
        'figures_verified':sum(r['ok'] and r['kind'].endswith('_figure') for r in rows),
        'mirrors_verified':sum(r['ok'] and r['kind']=='mirror_figure' for r in rows),
        'new_figures_verified':sum(r['ok'] and r['kind']=='new_figure' for r in rows),
        'historical_figures_verified':sum(r['ok'] and r['kind']=='historical_figure' for r in rows),
        'historical_figures_not_fetched':0 if args.all_local else 78}
    result['ok']='editor' in result and all(result['editor']['checks'].values()) and all(r['ok'] for r in rows)
    return result

def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument('base',metavar='BASE',help='HTTP(S) root of thesis-studio, with or without a trailing slash')
    p.add_argument('-o','--output',type=Path,help='Output UTF-8 JSON, stdout if omitted')
    p.add_argument('--readback',type=Path,help='Optional source and download hashes from github_readback.json')
    p.add_argument('--all-local',action='store_true',help='Also fetch and decode 77 older same-site figures')
    p.add_argument('--workers',type=int,choices=range(1,5),default=3)
    p.add_argument('--retries',type=int,choices=range(0,5),default=2)
    p.add_argument('--timeout',type=float,default=100,help='Per-read timeout in seconds')
    args=p.parse_args()
    u=urlsplit(args.base)
    if u.scheme not in ('http','https') or not u.hostname or u.username or u.password or u.query or u.fragment or args.timeout<=0:
        p.error('Use a plain http(s) directory and positive timeout')
    try:
        report=run(args)
    except Exception as err:
        report={'ok':False,'error':type(err).__name__}
    text=json.dumps(report,indent=2,ensure_ascii=False)+'\n'
    if args.output:
        args.output.write_text(text,encoding='utf-8')
        print('PASS' if report['ok'] else 'FAIL',json.dumps(report.get('summary',{})))
    else:
        sys.stdout.buffer.write(text.encode('utf-8'))
    return 0 if report['ok'] else 1
if __name__=='__main__':
    raise SystemExit(main())
