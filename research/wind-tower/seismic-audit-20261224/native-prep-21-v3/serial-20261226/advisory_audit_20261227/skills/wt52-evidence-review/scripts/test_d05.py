"""Negative tests use in-memory mutations. They never touch original records."""
import argparse,json
from pathlib import Path
from unittest.mock import patch
import audit_d05 as m
if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('source',type=Path)
    src=a.parse_args().source
    results=m.audit(src)
    orig=m.rows
    passed=[]
    def fake(*args,**kwargs):
        d=orig(*args,**kwargs)
        if args[1]==file:
            key=next(iter(d))
            d[key][col]=bad
        return d
    for file,col,bad in [('sample90','t250_eq_s','7.005'),('sample90','miss_pct','nan'),
                         ('paired_vectors','WE_X','1.2'),('paired_vectors','theta_deg','100'),
                         ('paired_vectors','global_s','0'),('compare90','pct_90_over_30','99')]:
        with patch.object(m,'rows',fake):
            try:m.audit(src)
            except ValueError:passed.append(col)
            else:raise RuntimeError('mutation accepted '+col)
    results['rejected_corruptions']=passed
    print(json.dumps(results,indent=2))
