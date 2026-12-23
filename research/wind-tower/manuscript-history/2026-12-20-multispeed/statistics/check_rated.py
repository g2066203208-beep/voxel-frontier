"""Run sanity checks using only the historical two-wind rated dataset. No report files."""
import argparse
from pathlib import Path

import assess as a


def check_rated(folder):
    p = (folder/'pairs.csv').read_bytes()
    c = (folder/'peak_components.csv').read_bytes()
    cases, parts = a.load_rows(p,c)
    a.require((len(cases),len(parts))==(28,140),'not the two-wind historical dataset')
    try:
        a.verify(cases,parts)
    except ValueError as exc:
        a.require('got 28/84 rows' in str(exc),str(exc))
    else:
        raise ValueError('full audit unexpectedly accepted incomplete input')

    winds = ((11.4,'NTM'),(11.4,'1ETM'))
    rows = a.verify_values(cases,parts)
    comparisons,stats = a.comparisons(rows,winds)
    loo,stab = a.deletion(rows,winds)
    timing,ctrl = a.timing(rows,winds)
    gaps = a.gap_stats(timing,winds)
    records = a.record_controls(rows,winds)
    expected = [84,42,96,576,72,28,8,8,252]
    actual = list(map(len,(rows,comparisons,stats,loo,stab,timing,ctrl,gaps,records)))
    a.require(actual==expected,actual)
    [g]=[q for q in ctrl if q['window']=='event' and q['group']=='all']
    a.require(g['U_eq']=='EQ05' and g['A_eq']=='EQ04' and
              g['U_wind']==g['A_wind']=='11.4_1ETM',g)
    for k,v in [('U_m',1.917957659612253),('A_ms2',1.0448300144069689),
                ('t_U_s',61.215),('t_A_s',69.085),
                ('A_minus_U_s_in_U_pair',6.985),('A_minus_U_s_in_A_pair',7.160)]:
        a.require(a.equal(g[k],v),k)
    [q] = [q for q in stats if q['window']=='event' and q['metric']==a.U and
           q['quantity']=='combined_diff']
    a.require(q['positive']==7 and a.equal(q['median'],.09267642572067603),q)
    print('OK: 14 archived rated pairs, 28 pair-window rows, 140 components. Incomplete input rejected.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline',type=Path)
    check_rated(parser.parse_args().baseline)
