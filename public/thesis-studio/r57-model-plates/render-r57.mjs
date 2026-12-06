// Run: node render-r57.mjs R57_NTM_PILOT.inp R57_model_plate.svg
import fs from 'node:fs';
function renderR57(s){
 const parts={},inst={}; const round=v=>Math.round(v*10)/10; const esc=x=>String(x).replace(/&/g,"&amp;").replace(/</g,"&lt;");
 for(const m of s.matchAll(/^\*Instance, name=([^,\r\n]+), part=([^\r\n]+)\r?\n([\s\S]*?)^\*End Instance/gm)){const a=m[3].trim().split(/\r?\n/).filter(x=>x.trim());if(a.length>1)throw Error("unexpected rotation "+m[2]);inst[m[2]]=a.length?a[0].trim().split(/\s*,\s*/).map(Number):[0,0,0]}
 for(const m of s.matchAll(/^\*Part, name=([^\r\n]+)\r?\n([\s\S]*?)^\*End Part/gm)){const n=m[1],b=m[2],nodes=new Map((b.match(/^\*Node[^\n]*\n([\s\S]*?)(?=^\*)/m)?.[1]||"").trim().split(/\r?\n/).filter(Boolean).map(l=>{const a=l.trim().split(/\s*,\s*/).map(Number);return [a[0],a.slice(1,4).map((v,i)=>v+inst[n][i])]}));const elems=[...b.matchAll(/^\*Element, type=([^\r\n,]+)[^\n]*\n([\s\S]*?)(?=^\*)/gm)].filter(x=>/^(B31|T3D2|C3D8R|C3D8I)$/.test(x[1])).flatMap(x=>x[2].trim().split(/\r?\n/).map(l=>({type:x[1],ids:l.trim().split(/\s*,\s*/).map(Number).slice(1)})));parts[n]={nodes,elems,mat:b.match(/^\*Solid Section,.*material=([^\r\n,]+)/m)?.[1]||"",name:n}}
 const names=Object.keys(parts);if(names.length!==100||Object.keys(inst).length!==100)throw Error("unexpected assembly identity");
 const add=(a,b)=>a.map((v,i)=>v+b[i]),sub=(a,b)=>a.map((v,i)=>v-b[i]),mul=(a,k)=>a.map(v=>v*k),dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],unit=a=>mul(a,1/(Math.hypot(...a)||1)),avg=a=>mul(a.reduce(add,[0,0,0]),1/a.length);
 const facesIdx=[[0,1,2,3],[4,7,6,5],[0,4,5,1],[1,5,6,2],[2,6,7,3],[3,7,4,0]];
 function surface(p){const map=new Map;for(const e of p.elems){if(!e.type.startsWith("C3D8"))continue;if(e.ids.length!==8)throw Error("hex topology "+p.name);let v=e.ids.map(id=>p.nodes.get(id));if(v.some(x=>!x))throw Error("missing node");let ctr=avg(v);for(const idx of facesIdx){let ids=idx.map(i=>e.ids[i]),key=ids.slice().sort((a,b)=>a-b).join(",");if(map.has(key)){map.delete(key);continue}let q=idx.map(i=>v[i]),c=avg(q),n=unit(cross(sub(q[1],q[0]),sub(q[2],q[0])));if(dot(n,sub(c,ctr))<0){q=q.slice().reverse();n=mul(n,-1)}map.set(key,{q,c,n,p:p.name,mat:p.mat})}}return [...map.values()]}
 const solids=names.filter(n=>/^(CSEG|SSEG)_|^FLANGE_SOLID$/.test(n));const surf=Object.fromEntries(solids.map(n=>[n,surface(parts[n])]));
 function camera(az,el,scale,cx,cy,origin=[0,0,0]){const a=az*Math.PI/180,b=el*Math.PI/180,D=[Math.sin(a)*Math.cos(b),Math.sin(b),Math.cos(a)*Math.cos(b)],R=[Math.cos(a),0,-Math.sin(a)],U=cross(D,R);return {D,R,U,scale,cx,cy,origin,proj:v=>[round(cx+dot(sub(v,origin),R)*scale),round(cy-dot(sub(v,origin),U)*scale)]}}
 const cols={C70:[166,187,191],C65:[218,212,195],steel:[109,146,171],flange:[93,121,145],long:"#a34b38",hoop:"#49748c",pt:"#b38a37",rna:"#364f68"};
 const color=(f,cam)=>{let base=f.p==="FLANGE_SOLID"?cols.flange:f.p.startsWith("SSEG")?cols.steel:cols[f.mat]||cols.C65;let l=0.62+0.38*Math.max(0,dot(f.n,unit(add(cam.D,add(mul(cam.U,0.75),mul(cam.R,-0.45))))));return "#"+base.map(v=>Math.max(0,Math.min(255,Math.round(v*l))).toString(16).padStart(2,"0")).join("")};
 const path=(pts,close=true)=>"M"+pts.map(v=>v.join(",")).join("L")+(close?"Z":"");
 function draw(cam,solidNames,lineNames=[],mesh=false,onlyOuter=false){let f=[];for(let n of solidNames){for(let a of surf[n]){if(dot(a.n,cam.D)<0.00001)continue;if(onlyOuter&&Math.abs(a.n[1])<0.75&&dot(a.n,[a.c[0],0,a.c[2]])<0)continue;f.push({d:dot(a.c,cam.D),p:path(a.q.map(cam.proj)),fill:color(a,cam),stroke:mesh?"#61717a":"none",sw:mesh?0.27:0})}}for(let n of lineNames){let p=parts[n];for(let e of p.elems){if(!/^(B31|T3D2)$/.test(e.type))continue;let q=e.ids.map(id=>p.nodes.get(id));if(q.some(x=>!x))throw Error("missing line node");let st=n.startsWith("RBLONG")?cols.long:n.startsWith("RHOOP")?cols.hoop:n.startsWith("PT")?cols.pt:cols.rna;f.push({d:dot(avg(q),cam.D),p:path(q.map(cam.proj),false),fill:"none",stroke:st,sw:n.startsWith("RNA")?1.8:n.startsWith("PT")?1.4:n.startsWith("RBLONG")?0.8:0.6})}}f.sort((a,b)=>a.d-b.d);return f.map(a=>`<path d="${a.p}" fill="${a.fill}"${a.stroke!=="none"?` stroke="${a.stroke}" stroke-width="${a.sw}"`:""}/>`).join("")}
 function ring(p,y,cam,outer=true){let ns=[...p.nodes.values()].filter(v=>Math.abs(v[1]-y)<1e-5);let rr=ns.map(v=>Math.hypot(v[0],v[2])),r=outer?Math.max(...rr):Math.min(...rr);let q=ns.filter((v,i)=>Math.abs(rr[i]-r)<1e-5).sort((a,b)=>Math.atan2(a[2],a[0])-Math.atan2(b[2],b[0]));return q}
 const C=solids.filter(x=>x.startsWith("CSEG")),S=solids.filter(x=>x.startsWith("SSEG"));let total=names.reduce((a,n)=>a+parts[n].nodes.size,0),counts={};for(let n of names)for(let e of parts[n].elems)counts[e.type]=(counts[e.type]||0)+1;
 const t=(x,y,str,size=18,weight=400,anchor="start",fill="#202a30")=>`<text x="${x}" y="${y}" font-size="${size}" font-weight="${weight}" text-anchor="${anchor}" fill="${fill}">${esc(str)}</text>`;
 const line=(x1,y1,x2,y2,stroke="#65747a",width=1,dash="")=>`<path d="M${x1},${y1}L${x2},${y2}" fill="none" stroke="${stroke}" stroke-width="${width}"${dash?` stroke-dasharray="${dash}"`:""}/>`;
 const panel=(x,y,letter,label)=>t(x,y,`(${letter})  ${label}`,20,600);
 const dim=(x,y1,y2,label)=>line(x,y1,x,y2,"#4b5a62",1.2)+line(x-5,y1,x+5,y1)+line(x-5,y2,x+5,y2)+`<text x="${x-10}" y="${(y1+y2)/2}" transform="rotate(-90 ${x-10} ${(y1+y2)/2})" font-size="15" text-anchor="middle" fill="#40525c">${esc(label)}</text>`;
 const camA=camera(7,5,2.13,215,795),camB=camera(15,6,4.48,548,795),camC=camera(35,26,42,880,405,[0,109.2,0]),camD=camera(35,25,43,1220,405,[0,109.2,0]),camE=camera(0,90,30,883,690,[0,112.1,0]),camF=camera(0,90,30,1220,690,[0,112,0]);
 let svg=`<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="930" viewBox="0 0 1440 930"><title>R57 混合塔架真实有限元模型及关键构造</title><desc>由Abaqus INP真实节点、单元和实例平移计算正交投影；叶片为B31中心线，不是实体叶片。局部隐藏零件，不改变坐标；纵筋环筋为真实T3D2中心线。</desc><rect width="1440" height="930" fill="white"/><g font-family="Noto Sans CJK SC, Microsoft YaHei, SimSun, sans-serif">`;
 svg+=panel(30,37,"a","整机有限元装配")+panel(434,37,"b","塔架分段与材料")+panel(740,37,"c","钢混转换区")+panel(1080,37,"d","第31节配筋");
 svg+=line(420,55,420,833,"#d6dde0")+line(719,55,719,833,"#d6dde0")+line(1050,55,1050,833,"#d6dde0")+line(738,490,1420,490,"#d6dde0");
 svg+=draw(camA,solids,["RNA_FLEX_DPM"],false,true);
 // Mark real hub/nacelle mass nodes only.
 for(let id of [900001,900002]){let n=parts.RNA_FLEX_DPM.nodes.get(id);if(n){let q=camA.proj(n);svg+=`<circle cx="${q[0]}" cy="${q[1]}" r="3.6" fill="#364f68" stroke="white" stroke-width="0.7"/>`}}
 svg+=t(31,94,"B31 柔性叶片中心线",14,400)+line(157,99,camA.proj(parts.RNA_FLEX_DPM.nodes.get(100025))[0],camA.proj(parts.RNA_FLEX_DPM.nodes.get(100025))[1],"#78858b",0.9);
 svg+=t(32,823,"RNA：梁单元与质量点；非实体叶片",14,400);
 svg+=draw(camB,solids,[],false,true);
 for(let n of [...C,...S]){let p=parts[n],ys=[...p.nodes.values()].map(v=>v[1]),lo=Math.min(...ys),hi=Math.max(...ys),y=camB.proj([0,(lo+hi)/2,0])[1];let q=ring(p,hi,camB,true);if(q.length>2){let vis=q.filter(v=>dot([v[0],0,v[2]],camB.D)>=-1e-7);if(vis.length>2){vis=vis.sort((a,b)=>camB.proj(a)[0]-camB.proj(b)[0]);svg+=`<path d="${path(vis.map(camB.proj),false)}" fill="none" stroke="#56636a" stroke-width="0.65"/>`}}
 let label=n.replace("CSEG_","C").replace("SSEG_","S");svg+=line(576,y,594,y,"#a1adb3",0.7)+t(600,y+4,label,12,400)}
 const yy=y=>camB.proj([0,y,0])[1];svg+=dim(452,yy(158),yy(0),"158 m")+dim(485,yy(158),yy(112),"46 m")+dim(485,yy(112),yy(0),"112 m");svg+=line(508,yy(112),572,yy(112),"#526b7b",1.6,"4 3");
 svg+=t(546,823,"C1–C31 / S1–S4",14,500,"middle");
 // Actual top concrete and flange, steel hidden to reveal interface.
 svg+=draw(camC,["CSEG_31","FLANGE_SOLID"],[],true);
 svg+=t(749,76,"隐藏上部钢塔，显示实际法兰",14,400)+t(749,449,"C31 + FLANGE_SOLID",15,500)+t(749,470,"实体单元表面投影",13,400);
 svg+=draw(camD,[],["RBLONG_31","RHOOP_31"],false);
 svg+=t(1082,76,"隐藏混凝土，保留钢筋中心线",14,400)+t(1082,449,`${parts.RBLONG_31.elems.length} 根纵筋线单元`,15,500)+t(1082,470,`${parts.RHOOP_31.elems.length} 环筋/拉筋线单元`,13,400);
 svg+=panel(740,527,"e","法兰俯视")+panel(1080,527,"f","C31 顶部截面");
 svg+=draw(camE,["FLANGE_SOLID"],[],true);
 // top section from actual outer and inner ring nodes, plus actual longitudinal top-end cross positions and PT coordinates.
 let top=parts.CSEG_31,yt=Math.max(...[...top.nodes.values()].map(v=>v[1])),out=ring(top,yt,camF,true),inn=ring(top,yt,camF,false);svg+=`<path d="${path(out.map(camF.proj))} ${path(inn.map(camF.proj))}" fill="#e4ded0" fill-rule="evenodd" stroke="#63747b" stroke-width="1.2"/>`;
 let lr=parts.RBLONG_31,hy=Math.max(...[...lr.nodes.values()].map(v=>v[1]));for(let v of lr.nodes.values()){if(Math.abs(v[1]-hy)<1e-5){let q=camF.proj(v);svg+=`<circle cx="${q[0]}" cy="${q[1]}" r="1.55" fill="${cols.long}"/>`}}
 for(let e of parts.PT_36X15P2.elems){let q=camF.proj(parts.PT_36X15P2.nodes.get(e.ids[0]));svg+=`<circle cx="${q[0]}" cy="${q[1]}" r="2" fill="${cols.pt}" stroke="white" stroke-width="0.45"/>`}
 svg+=t(883,800,"100 mm 厚实体法兰 · 实际网格孔洞",13,400,"middle")+t(1220,800,"外径 4.970 m / 内径 3.970 m",14,500,"middle")+t(1220,820,"纵筋顶端与预应力筋平面投影",13,400,"middle");
 // legend
 svg+=line(30,855,1410,855,"#c9d2d7");
 const legend=[[cols.C70,"C70"],[cols.C65,"C65"],[cols.steel,"Q355 钢塔"],[cols.flange,"实体法兰"],[cols.long,"纵筋"],[cols.hoop,"环筋/拉筋"],[cols.pt,"预应力筋"],[cols.rna,"RNA 梁"]];
 legend.forEach((z,i)=>{let x=32+i*175,fill=Array.isArray(z[0])?"rgb("+z[0].join(",")+")":z[0];svg+=`<rect x="${x}" y="872" width="19" height="13" rx="2" fill="${fill}"/>`+t(x+27,883,z[1],14,400)});
 svg+=t(30,915,"数据源：R57_NTM_PILOT.inp（Abaqus/CAE 2025）；所有图为未变形有限元几何投影，局部视图独立比例。",12,400)+"</g></svg>";
 return {svg,audit:{parts:names.length,instances:Object.keys(inst).length,nodes:total,elementTypesRendered:counts,solidBoundaryFaces:Object.values(surf).reduce((a,v)=>a+v.length,0),c31Long:parts.RBLONG_31.elems.length,c31Hoop:parts.RHOOP_31.elems.length,pt:parts.PT_36X15P2.elems.length,concreteParts:C.length,steelParts:S.length,svgChars:svg.length}}
}
const s=fs.readFileSync(process.argv[2],'utf8'); const {svg,audit}=renderR57(s); fs.writeFileSync(process.argv[3],svg); console.log(JSON.stringify(audit,null,2));
