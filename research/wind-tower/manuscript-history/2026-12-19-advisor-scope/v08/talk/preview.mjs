import fs from 'node:fs/promises'
import {createRequire} from 'node:module'
import {pathToFileURL as moduleUrl} from 'node:url'
const runtime=createRequire(import.meta.url).resolve('@oai/artifact-tool',{paths:[process.env.RUNTIME_NODE_MODULES||process.cwd()]})
const {PresentationFile,FileBlob}=await import(moduleUrl(runtime).href)
const mode=process.argv[2]||'before'
const p=await PresentationFile.importPptx(await FileBlob.load(process.argv[3]||'../repo/research/wind-tower/manuscript-history/2026-12-18-native-i9/deliver/Advisor.pptx'));
await fs.mkdir(mode,{recursive:true})
const data=await p.inspect({select:'$.slides[*]',include:['id','layout','elements.id','elements.kind','elements.name','elements.text','elements.position','notes.text']});
await fs.writeFile(mode+'/inspect.json',JSON.stringify(data.records,null,2))
for(let [i,s] of p.slides.items.entries()){await fs.writeFile(mode+'/'+i+'.png',new Uint8Array(await(await p.export({slide:s,format:'png',scale:1})).arrayBuffer())); await fs.writeFile(mode+'/'+i+'.json',await (await s.export({format:'layout'})).text())}
const owners=[[8,3,2],[9,2,3],[10,3,3],[13,3,3]]
for(const [n,i,j] of owners){
 const table=p.slides.items[n-1].tables.items[0]
 table.cells.set(0,0,'首格'+n)
 table.cells.set(i,j,'末格'+n)
}
const test=mode+'/edit-test.pptx'
await (await PresentationFile.exportPptx(p)).save(test)
const q=await PresentationFile.importPptx(await FileBlob.load(test))
const records=(await q.inspect({select:'$.slides[*]',include:['elements.kind','elements.text']})).records
for(const [n] of owners){
 const body=records[n-1].elements.find(x=>x.kind==='table').text
 if(!body.startsWith('首格'+n)||!body.endsWith('末格'+n))throw Error('cell test failed '+n)
}
await fs.writeFile(mode+'/edit-test.json',JSON.stringify(owners))
