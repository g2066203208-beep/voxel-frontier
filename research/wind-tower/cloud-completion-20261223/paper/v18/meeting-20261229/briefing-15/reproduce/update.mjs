import fs from "node:fs/promises";import {PresentationFile,FileBlob} from "@oai/artifact-tool";const presentation=await PresentationFile.importPptx(await FileBlob.load("LiangYu_progress_20261229.pptx"));
async function revise(presentation,specs,notes,isLive=false){
const F='Microsoft Yahei',B='#00458E',Ink='#153655',Muted='#304D6B',Deep='#003F80',Teal='#005C59',pos=(x,y,w,h)=>({left:x,top:y,width:w,height:h});
const style=(size,bold,color,alignment='center')=>({typeface:F,fontSize:(size*4/3),color,bold,alignment,verticalAlignment:'middle',wrap:'square',autoFit:'none',insets:{top:0,bottom:0,left:0,right:0}});
const log=[];
for(const [pg,v]of Object.entries(specs)){
 const slide=presentation.slides.getItem(Number(pg)-1), b=[...slide.shapes.items],t=slide.tables.items[0];
 if (isLive&&v.id!==slide.id)throw Error('page changed '+pg);
 if(v.cover){let tx=t.getCell(1,0).text;const f=String(tx);if(f!=='汇报日期')tx.replace(f,'汇报日期');let dt=t.getCell(1,1).text;if(String(dt)!=='2026 年 12 月')dt.replace(String(dt),'2026 年 12 月');log.push([pg,'cover']);continue}
 if(b[0].name!=='Title'||!b.some(sh=>sh.name==='Page number'))throw Error('template '+pg);
 const label=(k,val,x,y,w,h,role='text',align='center')=>{
  const a=typeof k==='string'?slide.shapes.add({name:k,geometry:'textbox',position:pos(x,y,w,h),fill:'none',line:{style:'solid',fill:'none',width:0}}):b[k];
  if(!a||a.name==='Page number')throw Error(pg+' index '+k);
  a.position=pos(x,y,w,h);a.text=val;
  let [sz,bold,col]=({head:[16.5,true,Ink],sub:[16.5,false,Ink],result:[17,true,Deep],axis:[14,false,Muted],text:[16,false,Ink],note:[15,false,Muted],em:[18,true,Deep],info:[16.5,false,Ink]})[role];
  a.text.style=style(sz,bold,col,align);if(role==='sub')a.name='Subtitle';if(role==='head')a.name='Panel heading';
 };
 const title=b[0];if(String(title.text)!==v.title)title.text.replace(String(title.text),v.title);
 if(v.sub)label(v.subidx??1,v.sub,36,85,1208,49,'sub');
 for(const item of v.boxes??[])label(...item);
 if(v.result)label(v.result[0],v.result[1],34,586,1212,66,'result');
 for(const k of (v.drop??[])){if(!b[k]||['Title','Page number'].includes(b[k].name))throw Error('drop '+pg);b[k].delete()}
 for (const [i,r] of (v.charts??[]).entries())if(r)slide.charts.items[i].position=pos(...r);
 for (const [i,r] of (v.imgs??[]).entries())if(r)slide.images.items[i].position=pos(...r);
 if(v.tab){
   const {pos:[x,y],w,h,values:arr,size=15,hits=[],prose=false,center=[],left=[],headsize}=v.tab;
   if(!t)throw Error('missing table '+pg);
   const sum=xs=>xs.reduce((a,b)=>a+b,0);
   if(t.columns.items.length<w.length)t.insertColumns({index:t.columns.items.length,count:w.length-t.columns.items.length});
   if(t.rows.length<h.length)t.insertRows({index:t.rows.length,count:h.length-t.rows.length});
   if(t.rows.length!==h.length||t.columns.items.length!==w.length)throw Error('dimensions '+pg);
   t.position=pos(x,y,sum(w),sum(h)); w.forEach((z,i)=>{t.columns.get(i).width=z}); h.forEach((z,i)=>{t.rows[i].height=z});
   t.styleOptions={headerRow:false,firstColumn:false,bandedRows:false,bandedColumns:false,totalRow:false,lastColumn:false};
   t.borders.assign({style:'solid',width:1,fill:'#FFFFFF'});
   for(let r=0;r<h.length;r++)for(let c=0;c<w.length;c++){
     const cell=t.getCell(r,c);const value=arr[r][c];if(typeof value!=='string')throw Error('cell '+pg+':'+r+':'+c);
     if(String(cell.text)!==value)cell.value=value;
     const hi=hits.some(([row,col])=>row===r&&(col===c||col===-1)),align=center.includes(c)?'center':prose||c===0||left.includes(c)?'left':'right';
     cell.fill=!r?B:hi?'#D9EDEB':r%2?'#EEF4FA':'#F8FAFD';
     const pad=prose?15:(size>=16?12:9);
     cell.margins={top:3,bottom:3,left:pad,right:pad};cell.anchor='center';
     cell.text.style={typeface:F,fontSize:(!r&&headsize?headsize:size)*4/3,bold:!r||!c||hi,color:!r?'#FFFFFF':hi?Teal:!c?Deep:Ink,alignment:align,verticalAlignment:'middle',autoFit:'none',wrap:'square'};
   }
 }
 if(notes[pg])slide.speakerNotes.text=notes[pg];
 log.push([pg,String(title.text).slice(0,9),slide.charts.items.length,slide.tables.items.length])
}
return log;
}
async function concise(p,live,folder,opt,notes){
const fs=await import("node:fs/promises");
const read=async()=>(await p.inspect({select:"$.slides[*]",include:["id","elements.id","elements.kind","elements.name"]})).records;
const rows=await read(),order=[1,2,6,10,12,13,15,22,24,26,27,29,28,17,30],orderIds=order.map(n=>p.slides.getItem(n-1).id);
if (rows.length!==31)throw Error('Expected original sequence; slides '+rows.length);
for(let [pg,v] of Object.entries(opt)) {
 const row=rows[pg-1], sl=p.slides.getItem(+pg-1);
 if(live&&sl.id!==v.id)throw Error("slide moved "+pg);
 let ci=-1;
 for(const el of row.elements){
  if(['Title','Page number'].includes(el.name))continue;
  if(el.kind==='chart' && (v.holdCharts??[]).includes(++ci))continue;
  if(el.kind==='image'&&v.holdImages)continue;
  p.delete(el.id);
 }
 if(v.maps)for(let i=0;i<v.maps.length;i++){
   let [left,top,width,height]=v.positions[i],data=await fs.readFile(folder+v.maps[i]);
   sl.images.add({blob:new Uint8Array(data),contentType:'image/png',fit:'contain',alt:v.alts[i],position:{left,top,width,height}});
 }
 if(v.tab){let a=v.tab;sl.tables.add({rows:a.values.length,columns:a.w.length,left:a.pos[0],top:a.pos[1],width:a.w.reduce((q,b)=>q+b),height:a.h.reduce((q,b)=>q+b),columnWidths:a.w,values:a.values})}
}
await revise(p,opt,notes,live);
if (notes[1])p.slides.getItem(0).speakerNotes.text=notes[1];
const keep=order.map(n=>rows[n-1].id);
for(const row of [...rows].reverse())if(!keep.includes(row.id))p.delete(row.id);
p.slides.reorder(keep);
const img=[2,0,1,0,0,1,3,0,1,2,2,2,0,6,0];
return p.slides.items.map((sl,i)=>{
 if(sl.id!==orderIds[i]||sl.images.items.length!==img[i])throw Error("order/images "+i+' '+sl.id+' '+sl.images.items.length);
 return [i+1,sl.id,sl.images.items.length,sl.tables.items.length,sl.charts.items.length];
});
}
const d=JSON.parse(await fs.readFile("current15.data.json","utf8"));console.log(await concise(presentation,false,"fields/",d.spec,d.notes));const sig=()=>{const hash=a=>{let x=2166136261;for(const b of JSON.stringify(a))x=Math.imul(x^b.charCodeAt(0),16777619);return (x>>>0).toString(16)};return presentation.slides.items.map((s,i)=>[i+1,s.id,s.charts.items.map(c=>[c.chartType,hash(c.series.items.map(q=>[q.name,q.categories,q.values])),c.series.items[0]?.categories?.length]),s.tables.items.map(t=>[t.rows.length,t.columns.items?.length,hash(t.rows.map(r=>r.cells.map(c=>String(c.text))))]),s.images.items.length,hash(String(s.speakerNotes.text)),s.shapes.items.filter(el=>el.name==='Page number').length])};await fs.writeFile("meeting_ready.sig.json",JSON.stringify(sig()));await (await PresentationFile.exportPptx(presentation)).save("meeting_ready.pptx");