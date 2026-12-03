from pathlib import Path
import json,hashlib
w=Path('work/v18');v=Path('work/v16/study.py').read_text(encoding='utf-8-sig')
v=v.replace("base=Path('work/v16')","base=Path('work/v18')").replace("[(4.5,.91,4),(4.5,1.82,8),(5.,1.82,8)]","[(5.,.91,4),(5.,1.82,8)]").replace("src=src.replace(","src=src.replace('[2,17,18,31]','[8,14,20,26]').replace(").replace("write_bytes((root/'extract_bench.py').read_bytes())","write_text((root/'extract_bench.py').read_text(encoding='utf8').replace('(2,17,18,31)','(8,14,20,26)'),encoding='utf8')")
(w/'run.py').write_text(v,encoding='utf8')
plan=dict(basis='V16 four known heights, two times; candidate chosen after viewing prior results',test_upper=[8,14,20,26],selection='fixed 6-segment spacing; all outside V16',time_s=5,primary_error='absolute gap difference between short model and detailed model, mm',indicator='absolute difference between short and long model gaps, mm',baselines=['short model opening','absolute difference of short and long area fractions'],score=['Spearman rank correlation with primary error','whether single highest-risk joint is captured','MAE from scaling indicator by one factor fit without intercept on eight historical states'],no_tuning=True)
(w/'plan.json').write_text(json.dumps(plan,indent=2))
print(hashlib.sha256((w/'plan.json').read_bytes()).hexdigest())
