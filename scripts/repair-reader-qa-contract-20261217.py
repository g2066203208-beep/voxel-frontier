from pathlib import Path
p=Path('scripts/qa-jiayu-browser.cjs');s=p.read_text()
old=''' assert.ok((await page.locator("#evidence-reader").innerText()).includes("184,080"),
   "ERA5 full 21-year source clock visible");'''
new=''' const era5Note=evidenceManifest.datasets.find(x=>x.id==="era5-wind-bins").note;
 assert.ok((await era5Record.innerText()).includes(era5Note),"ERA5 original provenance and derived-data limitation are displayed verbatim");
 assert.ok(/184080/.test(era5Note.replace(/,/g,""))&&era5Note.includes("不是原始"),"derived 31-bin statistics are not falsely described as the complete raw ERA5 archive");'''
if old in s:
    assert s.count(old)==1
    p.write_text(s.replace(old,new))
else:
    assert new in s
print('ERA5_DISCLOSURE_QA_FIXED')
