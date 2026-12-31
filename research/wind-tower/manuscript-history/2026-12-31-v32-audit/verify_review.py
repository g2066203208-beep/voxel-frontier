"""Run from this GitHub directory with Python 3.10+ and no extra packages.
Checks the cross-references and numeric statements, not the underlying mechanics.
"""
import sys,csv,re,math,json,hashlib
from pathlib import Path
from collections import Counter
from xml.etree import ElementTree
if not __debug__:raise RuntimeError("Run without -O")
root=Path(__file__).resolve().parent
def rows(name):
    with (root/(name+'.csv')).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))
def total(db,k):
    return sum(int(r[k]) for r in db)
def key(db,k):
    m={r[k]:r for r in db}
    assert len(m)==len(db)
    return m
def close(x,y,tol=5.01e-4):
    assert abs(float(x)-y)<tol,(x,y)
for name in ('README','ADVISOR_AND_STAGES','SECTION_6_2','TEXT_SUPPLEMENT','TEXT_REVIEW','GRID_CONTROL','FULL_CHECK',
             'TIME_CHECK','STRUCTURE_CHECK','SAME_TIME','PROTOCOL','METHOD_PRIOR','LITERATURE'):
    for p in re.findall(r'\]\(([^)]+)\)',(root/(name+'.md')).read_text(encoding='utf-8-sig')):
        if '://' not in p:
            assert (root/p.split('#')[0]).is_file(),(name,p)
for name in ('time_budget','outer_stress','wall_clock','gap_curve'):
    doc=ElementTree.parse(root/(name+'.svg'))
    assert doc.getroot().tag.endswith('svg')
a=rows('citation_links')
assert len(a)==125 and total(a,'printed_references_in_text')==241 and total(a,'entry_identical')==125
b=rows('supplement_corpus');o=rows('ocr_receipt');h=rows('supplement_text_hits')
assert len(b)==226 and total(b,'pages')==8845 and total(b,'normalized_length')==8266628
assert len(o)==149 and sum(int(x['ocr'])<16 for x in o)==76
assert len({x['V32_id'] for x in h if x['chapter']!='0'})==1
assert Counter(x['V32_id'] for x in h)=={'b0142':2122,'ch1-integrated-20261206-017':27}
assert max(int(x['whole_words_abstract']) for x in rows('supplement_positions'))==5
print('Text and references: 226 documents, 8845 pages, 125 references, 241 citations')
r=rows('tables_71')
assert len(r)==71 and total(r,'rows')==174795 and Counter(x['status'] for x in r)=={'original_tolerance':70,'symmetric_edges_checked':1}
assert len(rows('edge_difference'))==6 and len(rows('pulse_receipt'))==7
assert total(rows('direct_receipt'),'n')==308 and all(r['passed']=='True' for r in rows('direct_receipt'))
print('Tables: 70 within original tolerance, 1 equivalent after symmetric edge mapping')
z=rows('intervals');u=key(rows('raw_retest'),'case')
assert len(z)==len(u)==630 and total(u.values(),'point_times')==82624320
assert [total(z,t) for t in ('old','joint','add_locked','both')]==[1483,1555,201,1670]
for r in z:
    v=u[r['case']]
    assert int(v['old_fails'])==int(float(r['old_pct'])>1)
    assert int(v['joint'])==int(r['joint']) and int(v['locked'])==int(r['old'])+int(r['add_locked'])
    assert float(v['max_normalized_residual'])<0
assert Counter(int(r['add_locked']) for r in z)=={0:439,1:181,2:10}
assert sum(float(r['old_pct'])>1 for r in z)==191
assert sum(float(r['joint_pct'])>1 for r in z)==0
close(max(float(r['joint_pct'])for r in z),.997)
eq=[x for x in z if x['old']==x['joint']]
assert len(eq)==484 and sum(float(r['old_pct'])>1 for r in eq)==71
assert total(eq,'old')==1087 and 191-(1555-1483)==119
for n in (11,12,17,33):
    raw=rows('drop_'+str(n))
    assert len(raw)==2520
    for order in ('asc','desc'):
        part=[x for x in raw if x['test']=='continuous' and x['order']==order]
        assert total(part,'blocks')==(1555 if order=='asc' else 1556)
        assert total(part,'failure')==0
parts=rows('grid_prune')
assert sum(x['asc_ids']==x['optimal_ids'] for x in parts)==495
assert len(rows('grid_bounds'))==3150 and len(rows('removal_misses'))==82
assert total(rows('removal_proof'),'trials')==10080
gap=max(rows('gap_curve'),key=lambda x:float(x['miss4_pct']))
close(gap['miss4_pct'],1.078);close(gap['miss5_pct'],.952)
print('Time: 630 cases, 191 failures to zero, 1555 joint or 1684 locked, 1555 with forward removal')
e=rows('paired_detail')
assert len(e)==2105
for name,all_count,upper_count in [('STEEL40',289,19),('CONC10',56,22),('F103844',400,3)]:
    a=sorted((r for r in e if r['model']==name),key=lambda x:-float(x['base_local_MPa']))
    assert len(a)==421 and max(float(x['change_local_MPa']) for x in a)<-.0001
    assert sum(float(x['change_outer_MPa'])>.0001 for x in a)==all_count
    assert sum(float(x['change_outer_MPa'])>.0001 for x in a[:22])==upper_count
    if name=='CONC10':
        close(min(float(x['change_outer_MPa'])for x in a[:22]),.220)
        close(max(float(x['change_outer_MPa'])for x in a[:22]),.725)
        assert sum(float(x['change_outer_MPa'])>.0001 for x in a[:43])==32
        alt=sorted(a,key=lambda x:-float(x['base_outer_MPa']))
        assert set(x['frame'] for x in a[:22])==set(x['frame'] for x in alt[:22])
order=next(x for x in rows('order_summary') if x['order']=='geometry_first' and x['series']=='design')
close(order['min_delta'],-.750);close(order['min_cancel'],96.74,.005)
for a,b in zip(rows('errors_recheck'),(-8.46,38.75,7.45),strict=True):close(a['change_pct'],b,.005)
print('Structure: 2105 paired rows, 421 concrete frames, 22 of 22 high frames with opposite responses')
print('All summary checks passed')
