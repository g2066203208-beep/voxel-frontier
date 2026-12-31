"""Summarize continuous overlaps by V32 position. Only lengths and locators are released.
python text_positions.py
"""
from pathlib import Path as P
from text_screen import body,norm,digest,write
from collections import defaultdict,Counter
import json,re,unicodedata,csv
def tab(p):return list(csv.DictReader(open(p,encoding='utf-8-sig')))
v=json.loads(P('v32.json').read_text(encoding='utf-8-sig'))
source={k:s for i,sec,k,s in body('v32.json')}
intro={a['id']:a['text'] for a in v['chapters'][0]['blocks'] if a['id'] in ('b0139','b0142')}
source.update({k:norm(t) for k,t in intro.items()})
eng=unicodedata.normalize('NFKC',intro['b0142']).lower()
ranges=[(len(norm(eng[:m.start()])),len(norm(eng[:m.end()])))for m in re.finditer('[a-z]+',eng)]
groups=defaultdict(list)
h=tab('supplement_text_hits.csv')
for r in h:
    k=r['V32_id'];off=int(r['offset']);n=int(r['length'])
    assert digest(source[k][off:off+n].encode())[:16]==r['matched_hash']
    groups[k,off,n].append(r)
rows=[];stats=defaultdict(Counter);longest=defaultdict(Counter)
for (k,i,n),matches in sorted(groups.items(),key=lambda it:-it[0][2]):
    f=matches[0]
    cn=int(f['cn'])
    tag={'b0139':'Chinese_abstract','b0142':'English_abstract'}.get(k,'chapters')
    if k=='b0142':words=sum(a>=i and b<=i+n for a,b in ranges)
    else:words=0
    stats[tag]['hits']+=len(matches);stats[tag]['positions']+=1
    stats[tag]['ocr']+=sum(m['method']=='ocr' for m in matches)
    stats[tag]['cross']+=sum(m['method']=='page_boundary' for m in matches)
    longest[tag]['normalized']=max(n,longest[tag]['normalized'])
    longest[tag]['ideographs']=max(cn,longest[tag]['ideographs'])
    longest[tag]['whole_english_words_in_abstract']=max(words,longest[tag]['whole_english_words_in_abstract'])
    rows.append([tag,k,i,n,cn,words,len(matches),len(set(r['file_sha256'] for r in matches)),','.join(sorted(set(m['method'] for m in matches))),f['file_sha256'],f['start_page'],f['matched_hash']])
write('supplement_positions.csv',rows,'part V32_id offset length cn whole_words_abstract occurrences documents methods first_source start_page digest')
for k in ('chapters','Chinese_abstract','English_abstract'):
    print(k,dict(stats[k]),dict(longest[k]))
for part in ('chapters','Chinese_abstract','English_abstract'):
    print('example locations',part,[(k,n,source[k][i:i+n]) for tag,k,i,n,*z in rows if tag==part][:6])
