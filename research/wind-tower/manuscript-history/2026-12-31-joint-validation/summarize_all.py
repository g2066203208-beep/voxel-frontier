from pathlib import Path as P
import sys,json
from series import paired
from compare_clock import summarize
from mechanics import calculate
d=P('..').resolve()
r=P('C96B_data/receipt.json');assert json.loads(r.read_text())['unchanged']
P('C96B_odb.json').write_bytes(r.read_bytes())
if 'new' in sys.argv:paired(d,'C96','WE','C96B_data','C96A_data')
tags=['G624_WE','G324_WE','G324_W','G324_E','C96_WE']
summarize(d,tags)
calculate(d,['G648_WE']+tags)
