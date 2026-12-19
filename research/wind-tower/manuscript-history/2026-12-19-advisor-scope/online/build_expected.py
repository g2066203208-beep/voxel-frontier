"""Freeze a site verification reference from the readback commit and staging files.

python build_expected.py PATH_TO_GIT_REPO PATH_TO_STAGED_THESIS_STUDIO
Only expected.json in this script's directory is written. No external requests.
"""
from pathlib import Path
import hashlib,json,subprocess,sys
from argparse import ArgumentParser

root='public/thesis-studio/'
history='research/wind-tower/manuscript-history/2026-12-19-advisor-scope/'
version='V31-R52-06'
mirrors={'ch1-integrated-20261206-012':'dong-fig2.jpg','ch1-integrated-20261206-018':'xing-fig9.png'}
def sha(b):
    return hashlib.sha256(b).hexdigest()
def verify(value):
    if not value:
        raise ValueError('Manifest validation failed. No reference written.')
def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument('repo',type=Path)
    p.add_argument('site',type=Path)
    args=p.parse_args()
    r=json.loads((args.repo/history/'github_readback.json').read_bytes())
    r['origin']=history+'github_readback.json'
    r['version']=version
    r['expected']=dict(blocks=1045,figures=87,tables=77,equations=66,chapters=['front','01','02','03','04','05','06'])
    def git(*args_):
        return subprocess.check_output(['git','-C',args.repo,*args_])
    commit=r['commit']
    git_data=git('ls-tree','-r','-z',commit,'--',root).decode().split('\0')
    tree={line.split('\t')[1]:line.split('\t')[0].split()[-1] for line in git_data if line}
    printed=json.loads(git('show',commit+':'+history+'print/source_to_print.json'))
    index='editor-data/manuscript-advisor-v31.json'
    body=(args.site/index).read_bytes()
    verify(sha(body)==printed['source_sha256']==next(i['sha256'] for i in r['files'] if i['path']==root+index))
    actual=[b for c in json.loads(body)['chapters'] for b in c['blocks'] if b.get('figure_asset')]
    verify(len(printed['figures'])==len(actual)==87)
    r['figures']=[]
    for item,block in zip(printed['figures'],actual):
        key=item['id']
        verify(key==block['id'] and item['asset']==block['figure_asset'])
        local=item['asset'].removeprefix('./')
        if key in mirrors:
            local=f'thesis-figures/{version}/'+mirrors[key]
        verify(':' not in local and '..' not in local.split('/') and not local.startswith('/'))
        b=(args.site/local).read_bytes()
        row=dict(id=key,path=root+local,bytes=len(b),sha256=sha(b))
        if key in mirrors:
            verify(row['sha256']==item['sha256'] and item['asset'].startswith('https://'))
            row['origin']='print/source_to_print.json'
            row['kind']='mirror_figure'
        else:
            blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
            verify(tree[root+local]==blob)
            row['git_sha']=blob
            row['kind']='new_figure' if f'/{version}/' in local else 'historical_figure'
        r['figures'].append(row)
    verify(len({a['path'] for a in r['figures']})==87 and len({a['id'] for a in r['figures']})==87)
    Path(__file__).with_name('expected.json').write_text(json.dumps(r,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print('Verified 85 Git blobs and 2 print-source digests')
if __name__=='__main__':
    main()
