// Correct two annotation issues in the PR #65 sources. No source coordinates or values are changed.
import fs from 'node:fs/promises'
import path from 'node:path'
import {createRequire} from 'node:module'
const require=createRequire(path.resolve(process.env.SHARP_HOME||'../../docs','package.json')), sharp=require('sharp')
const dir=process.argv[2]||'../../docs/images/thesis-figures', out=process.argv[3]||'fig'
await fs.mkdir(out,{recursive:true})
for(const [id,file] of [['capacity','CH1-wind-capacity-2015-2025.svg'],['blade','图3-14 叶素相对速度、攻角及气动力分解示意图.svg']]){
 const old=await fs.readFile(path.join(dir,file),'utf8')
 let svg=old.replace(/font-family="[^"]+"/g,'font-family="Microsoft YaHei"')
 if(id==='capacity'){
 // Bar labels in one row below each baseline. Growth-rate labels stay adjacent to the line.
 svg=svg.replace('height="490" viewBox="0 0 1000 490"','height="520" viewBox="0 0 1000 520"').replace('height="490" fill="white"','height="520" fill="white"')
 .replace(/<text x="(\d+)" y="[\d.]+" text-anchor="middle" font-size="13">([\d,]+)<\/text>/g,(_,x,val)=>'<text x="'+(+x+12)+'" y="399" text-anchor="middle" fill="#215377" font-size="15">'+val+'</text>')
 .replace('y="400" text-anchor="middle">2015','y="400" text-anchor="middle">2015')
 .replace(/y="400" text-anchor="middle">(\d{4})/g,'y="423" text-anchor="middle">$1')
 .replace('<rect x="135" y="426"', '<g transform="translate(0,28)"><rect x="135" y="426"')
 .replace('</g></svg>','</g></g></svg>')
 .replace(/<text x="(\d+)" y="([\d.]+)" text-anchor="middle" font-size="13" fill="#9b5925">([^<]+)<\/text>/g,(_,x,y,v)=>{
 const [dx,dy]=({'438':[-18,-2],'590':[22,-6],'666':[0,34],'742':[9,-5],'818':[10,34],'894':[0,-27]})[x]||[0,-5]
 return '<text x="'+(+x+dx)+'" y="'+(+y+dy)+'" text-anchor="middle" font-size="15" fill="#793c0c" style="paint-order:stroke;stroke:white;stroke-width:3">'+v+'</text>'})
 }else{
 if(!svg.includes('方向约定见正文式（3-12）'))throw Error(file)
 svg=svg.replace('方向约定见正文式（3-12）','力的分解见式（3-25）和式（3-26）')
 }
 await fs.writeFile(path.join(out,id+'.svg'),svg)
 const img=await sharp(Buffer.from(svg),{density:150}).resize(2200).png().toBuffer()
 await fs.writeFile(path.join(out,id+'.png'),img);await sharp(img).resize(940).png().toFile(id+'.preview.png')
}

