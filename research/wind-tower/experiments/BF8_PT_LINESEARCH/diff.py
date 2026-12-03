from pathlib import Path
import difflib
def lines(f):return [l.strip() for l in Path(f).read_text(errors='replace').splitlines() if l.strip() and not l.startswith('**')]
a=lines('D:/temp/BF8_EQ01_design/BF8_EQ01.inp');b=lines('D:/temp/BF8_PT_linesearch_V13/BF8_PT_LS.inp');print(len(a),len(b))
if len(b)>len(a)*.99:
 i=b.index('*Controls, parameters=LINE SEARCH'); print(b[i-2:i+3]);print('only two controls lines differ:',a==b[:i]+b[i+2:])
