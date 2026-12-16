#!/usr/bin/env python3
"""Repair outdated browser selectors; do not suppress scientific source assertions."""
from pathlib import Path
import json
ROOT=Path('public/thesis-studio')
CHANGES=[]

def replace(path: Path, old: str, new: str, count: int=1):
    s=path.read_text(encoding='utf-8')
    if old not in s and new in s:
        return
    if s.count(old)!=count:
        raise ValueError(f'Unexpected source contract in {path}: {s.count(old)} matches for {old[:80]}')
    path.write_text(s.replace(old,new),encoding='utf-8')
    CHANGES.append({'path':str(path),'old':old,'new':new})

p=ROOT/'primary-evidence.js'
replace(p,' root.replaceChildren(E("p","evidence-hint","读取全部科研原始记录…"));',' root.dataset.renderState="loading";\n root.replaceChildren(E("p","evidence-hint","读取全部科研原始记录…"));')
replace(p,'    section.append(article);\n    await dataset(entry,article);','    article.dataset.evidenceId=entry.id;\n    section.append(article);\n    await dataset(entry,article);')
replace(p,'    section.append(article);await wave(m.waveform,article);','    article.dataset.evidenceId="esm-full";\n    section.append(article);await wave(m.waveform,article);')
replace(p,'    section.append(article);await model(m.model_settings,article);','    article.dataset.evidenceId="model-92";\n    section.append(article);await model(m.model_settings,article);')
replace(p,' }catch(e){root.replaceChildren(E("p","evidence-error","原始科研数据无法加载："+e.message))}',
 '  root.dataset.renderState=root.querySelector(".evidence-error")?"failed":"complete";\n }catch(e){root.dataset.renderState="failed";root.replaceChildren(E("p","evidence-error","原始科研数据无法加载："+e.message))}')
q=Path('scripts/qa-jiayu-browser.cjs')
replace(q,'const URL_SITE="https://g2066203208-beep.github.io/voxel-frontier/thesis-studio/";',
 'const URL_SITE=process.env.STUDIO_BASE_URL||"https://g2066203208-beep.github.io/voxel-frontier/thesis-studio/";')
old=''' await page.locator("#evidence-reader .evidence-detail .evidence-table tbody tr").first().waitFor({timeout:30000});
 assert.equal(await page.locator("#evidence-reader .evidence-dataset-card").count(),11,
   "9 source tables + one real-wave source status + 92 parameter archive");
 assert.equal(await page.locator("#evidence-reader .evidence-detail .evidence-table tbody tr").count(),31,
   "ERA5 full source bin table should have 31 rows");'''
new=''' await page.waitForFunction(()=>["complete","failed"].includes(document.querySelector("#evidence-reader")?.dataset.renderState),null,{timeout:60000});
 assert.equal(await page.locator("#evidence-reader").getAttribute("data-render-state"),"complete","all original datasets finish loading without errors");
 assert.equal(await page.locator("#evidence-reader .evidence-error").count(),0,"no swallowed source fetch/table errors");
 const evidenceResponse=await page.request.get(new URL("./primary-data/manifest.json",URL_SITE).href);
 assert.ok(evidenceResponse.ok(),"original data manifest accessible");
 const evidenceManifest=await evidenceResponse.json();
 assert.equal(evidenceManifest.datasets.length,9,"nine archived source datasets retained");
 const expectedEvidenceIds=[...evidenceManifest.datasets.map(x=>x.id),"esm-full","model-92"].sort();
 const evidenceArticles=page.locator("#evidence-reader .evidence-record-full[data-evidence-id]");
 assert.equal(await evidenceArticles.count(),11,"nine source datasets plus waveform and model parameter archive rendered inline");
 assert.deepEqual((await evidenceArticles.evaluateAll(nodes=>nodes.map(x=>x.dataset.evidenceId))).sort(),expectedEvidenceIds,"all original dataset identities present exactly once");
 const era5Record=page.locator('#evidence-reader [data-evidence-id="era5-wind-bins"]');
 assert.equal(await era5Record.locator(".evidence-table tbody tr").count(),31,"ERA5 source bin table has exactly 31 rows; other source tables counted separately");'''
replace(q,old,new)
replace(q,' await page.locator("#evidence-reader .evidence-dataset-card").filter({hasText:"ESM三分量同步加速度"}).click();\n const esmFigure=page.locator("#evidence-reader .evidence-detail .thesis-inline-figure img");',
 ' const esmRecord=page.locator(\'#evidence-reader [data-evidence-id="esm-full"]\');\n await esmRecord.scrollIntoViewIfNeeded();\n const esmFigure=esmRecord.locator(".thesis-inline-figure img").first();')
replace(q,'   const x=document.querySelector("#evidence-reader .evidence-detail .thesis-inline-figure img");',
 '   const x=document.querySelector(\'#evidence-reader [data-evidence-id="esm-full"] .thesis-inline-figure img\');')
# Preserve all unrelated PDF, bibliography, image, mobile and scientific-source gates.
assert '.evidence-dataset-card' not in q.read_text()
for token in ('184,080','31 rows','FULL_REFERENCE_CORPUS_OK','mobile has no horizontal overflow'):
    assert token in q.read_text(),token
Path('research/wind-tower/reviews/repair-20261217').mkdir(parents=True,exist_ok=True)
Path('research/wind-tower/reviews/repair-20261217/ui_changes.json').write_text(json.dumps(CHANGES,ensure_ascii=False,indent=2)+'\n')
print('UI_CONTRACT_REPAIR_APPLIED',len(CHANGES))
# Locate current/historical downloads for a subsequent evidence-aware version fix.
for f in ROOT.glob('*.js'):
    lines=f.read_text().splitlines()
    for i,line in enumerate(lines):
        if any(x in line for x in ('docx_parts','source.pdf','source.docx','manuscript-advisor-v31')):
            print('DOCUMENT_VERSION_CALLSITE',f.name,i+1,line[:1000])
