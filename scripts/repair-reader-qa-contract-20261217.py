from pathlib import Path
p=Path('scripts/qa-jiayu-browser.cjs');s=p.read_text()
old=''' assert.ok((await page.locator("#evidence-reader").innerText()).includes("184,080"),
   "ERA5 full 21-year source clock visible");'''
new=''' const era5Note=evidenceManifest.datasets.find(x=>x.id==="era5-wind-bins").note;
 assert.ok((await era5Record.innerText()).includes(era5Note),"ERA5 original provenance and derived-data limitation are displayed verbatim");
 assert.ok(/184080/.test(era5Note.replace(/,/g,""))&&era5Note.includes("不是原始"),"derived 31-bin statistics are not falsely described as the complete raw ERA5 archive");'''
if old in s:
    assert s.count(old)==1;s=s.replace(old,new)
else:assert new in s
old=''' await page.locator('#module-view .source-inline-open').filter({hasText:"风资源证据图谱"}).click();
 await page.locator('#original-source-inline-reader .evidence-table tbody tr').first().waitFor({timeout:30000});
 assert.ok((await page.locator('#original-source-inline-reader .evidence-table tbody tr').count())>=1,
  "GitHub research TSV displays as full original in-page table without redirect");'''
new=''' const catalogResponse=await page.request.get(new URL("./data/catalog.json",URL_SITE).href);
 assert.ok(catalogResponse.ok(),"registered module source catalog available");
 const catalog=await catalogResponse.json();
 const windModule=catalog.modules.find(x=>x.id==="windResource");
 assert.ok(windModule,"registered wind-resource module exists");
 const tableSource=(windModule.links||[]).find(x=>x.kind!=="template"&&/\\.(csv|tsv)$/i.test(x.url)&&x.url.includes("/voxel-frontier/blob/"));
 assert.ok(tableSource,"wind-resource module retains its original registered data table");
 const sourceDocument=page.locator('#module-view .record-source-workspace[data-module="windResource"] .record-document').filter({has:page.locator(".record-heading h2",{hasText:tableSource.label})});
 await sourceDocument.waitFor({timeout:30000});
 await sourceDocument.locator('.record-table tbody tr').first().waitFor({timeout:40000});
 assert.equal(await sourceDocument.getAttribute("data-source"),"loaded","registered research table actually fetched and rendered inline");
 assert.ok((await sourceDocument.locator('.record-table tbody tr').count())>=1,"original registered rows render without obsolete card navigation");'''
if old in s:
    assert s.count(old)==1;s=s.replace(old,new)
else:assert new in s
p.write_text(s)
print('ERA5_AND_INLINE_SOURCE_QA_CONTRACTS_FIXED')
