from pathlib import Path as P
from series import paired
from triplet import check
from compare_clock import summarize
import json
root=P('..').resolve()
r=P('G324_data/receipt.json');assert json.loads(r.read_text())['unchanged']
P('G324_odb.json').write_bytes(r.read_bytes())
for n in ('WE','W','E'):
 paired(root,'G324',n,'G324_data')
summarize(root,['G624_WE','G324_WE','G324_W','G324_E'])
check(root)
