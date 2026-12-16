#!/usr/bin/env python3
from pathlib import Path
import json
root=Path('public/thesis-studio');review=Path('research/wind-tower/reviews/repair-20261217')
changes=[]
def rep(path,old,new):
    s=path.read_text()
    if new in s and old not in s:return
    if s.count(old)!=1:raise ValueError(f'Expected one source contract {path}: {s.count(old)}: {old[:100]}')
    path.write_text(s.replace(old,new));changes.append({'path':str(path),'old':old,'new':new})
# An explicitly unavailable archived waveform is not a successful full numerical archive.
# Keep that warning visible and machine-readable; actual fetch errors continue to fail QA.
rep(root/'primary-evidence.js',
 '  err(host,"32,040×3全量原始数值目前尚未完成严格SHA一致性归档："+w.warning);',
 '  const unavailable=E("p","evidence-status-unavailable","32,040×3全量原始数值目前尚未完成严格SHA一致性归档："+w.warning);\n  unavailable.dataset.evidenceAvailability="unarchived";\n  host.append(unavailable);')
# Ensure canonical wrapper is installed after the preserved historical reader.
html=root/'index.html'
rep(html,'  <script defer src="./thesis-inline.js"></script>','  <script defer src="./thesis-inline.js"></script>\n  <script defer src="./current-thesis-reader.js?v=20261217"></script>')
# Current editor patches must be keyed to the actual JSON bytes, not the old Word hash.
wb=root/'manuscript-workbench.js'
rep(wb,'state.source=await response.json();','const sourceBytes=await response.arrayBuffer();state.source=JSON.parse(new TextDecoder().decode(sourceBytes));')
rep(wb,'state.baseSha=state.source.source.sha256;',"state.baseSha=state.source.online_revision?Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',sourceBytes)),x=>x.toString(16).padStart(2,'0')).join(''):state.source.source.sha256;")
rep(wb,"+' · Word母本 '+state.baseSha.slice(0,16)","+' · 正文指纹 '+state.baseSha.slice(0,16)")
rep(wb,"return toast('V8-R10新增章节尚未重排至Word，请先导出全文HTML或Markdown。');","return toast('当前修订稿尚未生成对应原生Word。请导出当前HTML或Markdown；历史Word不代表当前正文。');")
rep(wb,"return toast('当前在线正文已新增地震章节，旧Word母本无法完整导出。请导出全文HTML或Markdown；原版Word仍可独立下载。');","return toast('当前正文结构已与历史Word母本不同，不能将局部改写冒充完整新版DOCX。请导出当前HTML或Markdown；历史原件保留。');")
# Bump current version; retained local drafts with old base hash are backed up by existing logic.
p=root/'editor-data/manuscript-advisor-v31.json';doc=json.loads(p.read_text())
doc['online_revision']['version']='V31-EVIDENCE-REPAIR-20261217'
doc['online_revision']['date']='2026-12-17'
doc['online_revision']['repair_20261217']['current_reader_source_unified']=True
doc['online_revision']['repair_20261217']['local_draft_identity']='SHA256 of actual canonical JSON bytes; old drafts preserved in legacy backup rather than automatically overlaid'
p.write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n')
# Avoid racing competing reader modes.
r=root/'current-thesis-reader.js'
rep(r,'   const request=++version;container.dataset.thesisMode=mode;', '   const request=++version;current.disabled=true;historical.disabled=true;container.dataset.thesisMode=mode;')
rep(r,'console.error("CURRENT_MANUSCRIPT_ERROR",error);}\n  }','console.error("CURRENT_MANUSCRIPT_ERROR",error);}\n   finally{if(request===version){current.disabled=false;historical.disabled=false;}}\n  }')
qa=Path('scripts/qa-jiayu-browser.cjs')
# Emit real failures for diagnosis, not just a generic status.
rep(qa,' assert.equal(await page.locator("#evidence-reader").getAttribute("data-render-state"),"complete","all original datasets finish loading without errors");',
 ' const sourceErrors=await page.locator("#evidence-reader .evidence-error").allTextContents();\n assert.equal(await page.locator("#evidence-reader").getAttribute("data-render-state"),"complete","original sources render or explicitly disclose known absence; unexpected load errors: "+JSON.stringify(sourceErrors));')
rep(qa,' const esmFigure=esmRecord.locator(".thesis-inline-figure img").first();',
 ' if(!evidenceManifest.waveform.src){assert.equal(await esmRecord.locator(\'[data-evidence-availability="unarchived"]\').count(),1,"missing full waveform is visibly disclosed, not fabricated");}\n const esmFigure=esmRecord.locator(".thesis-inline-figure img").first();')
# Replace only the outdated chapter navigation/read checks; all source-PDF/mobile checks stay.
s=qa.read_text();start=s.index(' await page.locator("#thesis-reader .thesis-full-article h2").first().waitFor')
end=s.index(' await page.screenshot',start)
old=s[start:end]
new=''' await page.locator('#thesis-reader .current-thesis-content[data-render-state="complete"]').waitFor({timeout:30000});
 assert.equal(await page.locator("#thesis-reader .thesis-chapter-tab[data-chapter]").count(),6,"six canonical current chapters");
 const canonicalResponse=await page.request.get(new URL("./editor-data/manuscript-advisor-v31.json",URL_SITE).href);
 assert.ok(canonicalResponse.ok(),"canonical editor manuscript accessible");
 const canonicalBytes=await canonicalResponse.body();
 const canonical=JSON.parse(canonicalBytes.toString("utf8"));
 const canonicalHash=require("node:crypto").createHash("sha256").update(canonicalBytes).digest("hex");
 assert.equal(await page.locator("#thesis-reader .current-thesis-content").getAttribute("data-source-sha256"),canonicalHash,"homepage and editor read identical JSON bytes");
 const sixChapters=canonical.chapters.filter(c=>["01","02","03","04","05","06"].includes(c.id));
 assert.equal(await page.locator("#thesis-reader .current-manuscript-block").count(),sixChapters.reduce((n,c)=>n+c.blocks.length,0),"all canonical blocks rendered, not old markdown excerpts");
 await page.locator('#thesis-reader .thesis-chapter-tab[data-chapter="03"]').click();
 const currentChapter3=page.locator('#manuscript-chapter-03 .thesis-full-article');
 assert.ok((await currentChapter3.innerText()).length>12000,"complete current chapter 3 shown");
 assert.ok((await page.locator('#thesis-reader [data-block-id="v36-shaft-limit"]').innerText()).includes("1.2552%"),"corrected same-ramp metric visible in current reader");
 assert.equal(await page.locator("#thesis-reader .equation-render-error").count(),0,"canonical equations render without suppressed errors");
 await page.locator('#thesis-reader [data-thesis-mode="historical"]').click();
 await page.locator('#thesis-reader .current-thesis-content[data-render-state="historical"]').waitFor({timeout:30000});
 assert.equal(await page.locator('#thesis-reader .thesis-full-article[data-source="loaded"]').count(),6,"all six original historical chapters remain separately readable");
 await page.locator('#thesis-reader [data-thesis-mode="current"]').click();
 await page.locator('#thesis-reader .current-thesis-content[data-render-state="complete"]').waitFor({timeout:30000});
 await page.locator('#thesis-reader .thesis-chapter-tab[data-chapter="03"]').click();
'''
qa.write_text(s[:start]+new+s[end:]);changes.append({'path':str(qa),'old':old,'new':new})
(review/'reader_changes.json').write_text(json.dumps(changes,ensure_ascii=False,indent=2)+'\n')
print('CURRENT_READER_REPAIR_PASS',len(changes))
