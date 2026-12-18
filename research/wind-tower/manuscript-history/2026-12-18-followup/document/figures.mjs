import sharp from 'sharp'; import fs from 'node:fs/promises'; import path from 'node:path'
sharp.cache(false)
const m=JSON.parse(await fs.readFile(process.argv[2]||'../repo/public/thesis-studio/editor-data/manuscript-advisor-v31.json','utf8'))
await fs.mkdir('rendered',{recursive:true})
for(const b of m.chapters.flatMap(c=>c.blocks)){
 if(!b.figure_asset||b.figure_asset.startsWith('http'))continue;
 const p=path.join(process.argv[3]||'images',b.figure_asset)
 const q='rendered/'+b.id+'.png'
 try{await fs.access(q);continue}catch{}
 if(p.endsWith('.svg')){
 let svg=(await fs.readFile(p,'utf8')).replace(/font-family="[^"]+"/g,'font-family="Microsoft YaHei"').replace(/font-family:[^;}]+/g,'font-family:Microsoft YaHei')
 const tmp=Buffer.from(svg)
 const {width,height}=await sharp(tmp).metadata()
 await sharp(tmp,{density:Math.max(12,Math.min(300,Math.round(72*1800/width)))}).png().toFile(q)
 }else await sharp(p).resize({width:1800,withoutEnlargement:true}).png().toFile(q)
}
