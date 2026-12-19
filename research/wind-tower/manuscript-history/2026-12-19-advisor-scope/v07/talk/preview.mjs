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
