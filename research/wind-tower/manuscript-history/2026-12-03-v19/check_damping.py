from pathlib import Path
import sys
w=Path('work/v19')
src=Path('work/v18/check.py').read_text(encoding='utf-8-sig').replace("for data in ['base','external']:","for data in ['external']:").replace("sys.argv=['check.py']","sys.argv=['check.py','--damping','.02']").replace("dest=base/('check_'+data)","dest=w/'check_02_external'")
exec(src)
