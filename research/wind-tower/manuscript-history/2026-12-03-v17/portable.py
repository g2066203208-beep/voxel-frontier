from pathlib import Path
import zipfile,sys,shutil,subprocess,json,tempfile
w=Path('work/v17');v2=Path('outputs/整塔简化研究_V2');package=w/'简化模型复算.zip'
runner="""from pathlib import Path
import os,sys,subprocess,shutil
root=Path(__file__).resolve().parent;archive=Path(sys.argv[1]).resolve()
assert archive.is_file();os.chdir(root);os.environ['WIND_STUDY_ARCHIVE']=str(archive)
def run(*args):subprocess.run([sys.executable,*args],check=True)
for options in [[],['--damping','.02'],['--onset','60']]:run('work/v17/study.py',*options)
run('work/v17/capacity.py');run('work/v17/rom_scores.py');run('work/v17/test_pipeline.py')
"""
with zipfile.ZipFile(package,'w',zipfile.ZIP_DEFLATED) as z:
 z.writestr('run_study.py',runner)
 z.writestr('README.txt','Python 3 + numpy, scipy, pandas. 解压，在该目录运行 python run_study.py "R56_ALL_CASES_DELIVERY.zip的完整路径"。计算输出在 work/v17 下，screen.csv 为用量筛选，independent.csv 为独立积分复核，matched_windows.csv 为八股配置对照基准。native_test.json 是原生未完成作业的实测回执。\n')
 for f in ['study.py','common.py','capacity.py','source_loss.py','geometry.csv','rom_scores.py','test_pipeline.py','compare.py','native_test.json']:
  if f=='study.py':
   text=(w/f).read_text(encoding='utf-8-sig').replace("str(next(Path('D:/浏览器下载').glob('R56_ALL_CASES_DELIVERY.zip')))","os.environ['WIND_STUDY_ARCHIVE']");z.writestr('work/v17/'+f,text)
  else:z.write(w/f,'work/v17/'+f)
 for p in [v2/'study.py',v2/'simple_modes.npz',v2/'participation.txt',Path('outputs/混塔局部传力核验/section_modes.npz'),Path('outputs/简化论文定稿审阅/cases.csv')]:z.write(p,p.as_posix())
with tempfile.TemporaryDirectory() as tmp:
 with zipfile.ZipFile(package) as z:z.extractall(tmp)
 r=subprocess.run([sys.executable,'run_study.py',str(next(Path('D:/浏览器下载').glob('R56_ALL_CASES_DELIVERY.zip')))],cwd=tmp,check=True,stdout=subprocess.PIPE)
 import pandas as pd,numpy as np
 for f in ['cases.csv','screen.csv','independent.csv','matched_windows.csv','damping0.02_onset30/cases.csv','damping0.01_onset60/cases.csv']:
  a=pd.read_csv(w/f);b=pd.read_csv(Path(tmp,'work/v17',f));assert list(a.columns)==list(b.columns) or f=='matched_windows.csv'
  for k in a.columns:
   if pd.api.types.is_numeric_dtype(a[k]):assert np.allclose(a[k],b[k],equal_nan=True),f
   else:assert a[k].equals(b[k]),f
print('Clean replay matched three scenario result tables and the eight-strand reference.')
