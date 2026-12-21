"""Cross-check signed field differences, boundary histories, model pairs and parent file digests."""
from pathlib import Path
import numpy as np,hashlib,csv,json,sys
h=Path(__file__).resolve().parent
def sha(x):return hashlib.sha256(x.read_bytes()).hexdigest()
def read(x):
 with x.open(encoding='utf8',newline='')as fp:return list(csv.DictReader(fp))
def verify(w):
 results={}
 for mm,tag in [('100','A'),('120','A120')]:
  src=w.parent/'FE21'/tag/'run.odb'
  sig=json.loads((h.parent/f'native/A{mm}/initial.json').read_bytes())['contents_sha256']['run.odb']
  assert sha(src)==sig
  results[tag]=sig
  b,r=[(h/(name+mm)/'run.inp').read_text('ascii').splitlines() for name in 'BR']
  assert len(b)==len(r)
  diff=[(f,g)for f,g in zip(b,r) if f!=g]
  assert len(diff)==1 and diff[0][0].split(', ')==diff[0][1].split(', ')[::-1]
  for case in ('B'+mm,'R'+mm):
   q=h/case
   assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in (q/'run.sta').read_text()
   warnings=[i.strip() for i in (q/'run.msg').read_text().splitlines() if 'WARNING MESSAGES DURING' in i]
   results[case]=dict(odb_sha256=sha(q/'run.odb'),inp_sha256=sha(q/'run.inp'),warnings=warnings)
 rows=read(h/'equilibria.csv')
 assert len(rows)==12
 comparisons=[]
 for step in 'PG':
  grid={r['case']:r for r in rows if r['step']==step}
  for metric in ('outer138_MPa','inner137_MPa','C_S1_max_MPa','PT_MN','CT_MNm','S_MNm','F_PEEQ_max'):
   orig,mod,a,b,c,d=[float(grid[k][metric])for k in ('A','A120','B100','B120','R100','R120')]
   comparisons.append(dict(step=step,metric=metric,parent100_minus120=orig-mod,B100_minus120=a-b,R100_minus120=c-d,
      shift100=c-a,shift120=d-b,change_of_contrast=(c-d)-(a-b)))
 with (h/'sensitivity.csv').open('w',encoding='utf8',newline='')as fp:
  wr=csv.DictWriter(fp,fieldnames=list(comparisons[0]),lineterminator='\n');wr.writeheader();wr.writerows(comparisons)
 (h/'source.json').write_text(json.dumps(results,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':verify(Path(sys.argv[1]))
