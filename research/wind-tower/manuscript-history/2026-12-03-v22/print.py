from pathlib import Path
for f in ['degree_print.py','degree_pdf.py','degree_contents.py']:
 s=Path('work',f).read_text(encoding='utf-8-sig').replace('outputs/工作室学位论文','outputs/学位论文修订V22').replace('thesis-v10.pdf','10 MW级预应力分节混合塔架风震响应及干接缝验算边界研究.pdf').replace('thesis-print.html','论文全文.html')
 s=s.replace("if rel.startswith('degree-plates-v10/'):v=(o/'plates'/Path(rel).name).read_bytes()","if rel.startswith('thesis-figures/'):v=(o/'figures'/Path(rel).name).read_bytes()").replace("json.loads(git('show','eb83e68:public/thesis-studio/editor-data/owner-published-draft.json'))","json.loads((o/'owner-published-draft.json').read_bytes())")
 if f=='degree_pdf.py':s=s.replace("result['math']==125","result['math']==118")
 if f=='degree_print.py':
  s=s.replace("page.append('</html>')","page.append('<style>section:first-of-type h1:nth-of-type(2){break-before:page}section:nth-of-type(2) p{margin:.28em 0;line-height:1.59}p.caption{break-after:avoid}</style></html>')")
 exec(compile(s,f,'exec'),{'__name__':'__main__'})









