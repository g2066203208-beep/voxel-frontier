"""Check DOI registration, title/subtitle and year against thesis bibliography. Network sends DOI only."""
import csv,urllib.request,json,unicodedata,re,concurrent.futures as cf,time,sys
from urllib.parse import quote
from pathlib import Path as P
def norm(s):
 import html
 s=unicodedata.normalize('NFKD',html.unescape(re.sub('<[^>]*>','',s))).lower()
 return re.sub('[^a-z0-9\u3400-\u9fff]','',s)
base=P(sys.argv[1] if len(sys.argv)>1 else 'source_v32/source/evidence')
rows=list(csv.reader((base/'bibliography.csv').read_text('utf-8-sig').splitlines()))[1:]
def one(row):
 idx,cite,doi,registry=row[:4]
 if not doi:return
 use=(
  [('DataCite','https://api.datacite.org/dois/')] if registry=='DataCite' else
  [('Crossref','https://api.crossref.org/works/')] if registry=='Crossref' else
  [('Crossref','https://api.crossref.org/works/'),('DataCite','https://api.datacite.org/dois/')])
 fail=[]
 for agency,url in use:
  for attempt in range(3):
   try:
    url2=url+quote(doi if attempt==0 else doi.lower(),safe='/' if attempt!=1 else '')
    req=urllib.request.Request(url2,headers={'User-Agent':'AcademicBibliographyCheck/1.0','Accept':'application/json'})
    data=json.load(urllib.request.urlopen(req,timeout=12))
    if agency=='Crossref':
     d=data['message'];title=d['title'][0];link=d['DOI']
     years=sorted(set(str(d[k]['date-parts'][0][0]) for k in ('published','published-online','issued','published-print') if k in d))
    else:
     d=data['data']['attributes'];title=d['titles'][0]['title'];link=d['doi'];years=[str(d['publicationYear'])]
    checks=[doi.lower()==link.lower(),len(norm(title))>=5 and norm(title) in norm(cite),any(y in cite for y in years)]
    return [idx,doi,agency,'ok' if all(checks) else 'inspect',*map(int,checks),'/'.join(years),title[:220]]
   except Exception as e:
    fail.append(agency+':'+str(getattr(e,'code',type(e).__name__)))
    if getattr(e,'code',None)==404 and attempt:break
    time.sleep(0.45+attempt)
 return [idx,doi,registry,'unconfirmed','','','','',' '.join(sorted(set(fail)))]
if __name__=='__main__':
 with cf.ThreadPoolExecutor(max_workers=3) as pool,open('doi_check.csv','w',newline='',encoding='utf-8') as f:
  w=csv.writer(f,lineterminator='\n');w.writerow('ref doi registry status doi_ok title_contained year_present registered_years title_or_errors'.split())
  for r in pool.map(one,rows):
   if r:w.writerow(r);f.flush();print(r[0],r[3],flush=True)
