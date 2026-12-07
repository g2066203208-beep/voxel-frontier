const isA=(x,n)=>x.namespaceURI==='http://schemas.openxmlformats.org/drawingml/2006/main'&&x.localName===n;
const setBody=(body,val,d)=>{const ans=val.split('\n');const ps=[...body.children].filter(e=>isA(e,'p'));const A='http://schemas.openxmlformats.org/drawingml/2006/main';
 ps.forEach((p,i)=>{const nodes=[...p.children].filter(t=>isA(t,'r')||isA(t,'br')||isA(t,'fld'));const ref=nodes.find(n=>isA(n,'r'));const style=ref&&[...ref.children].find(x=>isA(x,'rPr'));
 const before=[...p.children].find(x=>isA(x,'endParaRPr'))||null;nodes.forEach(e=>e.remove());
 const lines=i===ps.length-1?ans.slice(i):[ans[i]??''];if(!lines.length)lines.push('');
 for(let j=0;j<lines.length;j++){if(j)p.insertBefore(d.createElementNS(A,'a:br'),before);
 const r=d.createElementNS(A,'a:r'), t=d.createElementNS(A,'a:t');if(style)r.append(style.cloneNode(true));t.textContent=lines[j];r.append(t);p.insertBefore(r,before)}
 });};
const crcTable=Array.from({length:256},(_,c)=>{for(let j=0;j<8;j++)c=(c&1)?0xedb88320^(c>>>1):c>>>1;return c>>>0});
function crc(b){let c=0xffffffff;for(const x of b)c=crcTable[(c^x)&255]^(c>>>8);return (c^0xffffffff)>>>0}
const txt=new TextDecoder(), enc=new TextEncoder();
async function unzip(buf){
 const b=new Uint8Array(buf),d=new DataView(buf);let end=b.length-22;
 while(end>=Math.max(0,b.length-65557)&&d.getUint32(end,true)!==0x06054b50)end--;
 if(end<0||d.getUint32(end,true)!==0x06054b50)throw Error('原稿不是有效的 PPTX');
 let p=d.getUint32(end+16,true), n=d.getUint16(end+10,true),out=[];
 for(let i=0;i<n;i++){
 const m=d.getUint16(p+10,true), len=d.getUint32(p+20,true), nl=d.getUint16(p+28,true),ex=d.getUint16(p+30,true),co=d.getUint16(p+32,true),o=d.getUint32(p+42,true),nm=txt.decode(b.subarray(p+46,p+46+nl));
 const loc=o+30+d.getUint16(o+26,true)+d.getUint16(o+28,true); const sec=b.slice(loc,loc+len);
 let data=sec;if(m===8)data=new Uint8Array(await new Response(new Blob([sec]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).arrayBuffer());else if(m!==0)throw Error('不支持原稿压缩格式');
 out.push([nm,data]);p+=46+nl+ex+co;
 }return out;
}
function zip(fs){
 const loc=[],cen=[];let offset=0,cs=0;
 for(const [n,b] of fs){const name=enc.encode(n),l=new Uint8Array(30+name.length),c=new Uint8Array(46+name.length),L=new DataView(l.buffer),C=new DataView(c.buffer),crc32=crc(b);
 L.setUint32(0,0x04034b50,true);L.setUint16(4,20,true);L.setUint16(6,2048,true);L.setUint32(14,crc32,true);L.setUint32(18,b.length,true);L.setUint32(22,b.length,true);L.setUint16(26,name.length,true);l.set(name,30);
 C.setUint32(0,0x02014b50,true);C.setUint16(4,20,true);C.setUint16(6,20,true);C.setUint16(8,2048,true);C.setUint32(16,crc32,true);C.setUint32(20,b.length,true);C.setUint32(24,b.length,true);C.setUint16(28,name.length,true);C.setUint32(42,offset,true);c.set(name,46);loc.push(l,b);cen.push(c);offset+=l.length+b.length;cs+=c.length;
 }const e=new Uint8Array(22),E=new DataView(e.buffer);E.setUint32(0,0x06054b50,true);E.setUint16(8,fs.length,true);E.setUint16(10,fs.length,true);E.setUint32(12,cs,true);E.setUint32(16,offset,true);
 return new Blob([...loc,...cen,e],{type:'application/vnd.openxmlformats-officedocument.presentationml.presentation'});
}

export async function migrateLegacy(source,draft,layout){
 if(!Object.keys(draft).length&&!Object.keys(layout).length)return source;
 const files=await unzip(source.buffer.slice(source.byteOffset,source.byteOffset+source.byteLength));
 for(const f of files){
  const m=f[0].match(/^ppt\/slides\/slide(\d+)\.xml$/);if(!m)continue;const prefix=m[1]+':';
  const changes=Object.entries(draft).filter(([k])=>k.startsWith(prefix));const boxes=Object.entries(layout).filter(([k])=>k.startsWith(prefix));if(!changes.length&&!boxes.length)continue;
  const d=new DOMParser().parseFromString(txt.decode(f[1]),'application/xml'), bodies=[...d.getElementsByTagNameNS('*','txBody')];
  for(const [k,v] of changes){const i=+k.split(':')[1];if(bodies[i])setBody(bodies[i],v,d)}
  const tree=d.getElementsByTagNameNS('*','spTree')[0];
  for(const [k,b] of boxes){
   const id=k.split(':')[1],o=[...tree.children].find(x=>x.getElementsByTagNameNS('*','cNvPr')[0]?.getAttribute('id')===id);
   const xf=o?.getElementsByTagNameNS('*','xfrm')[0]; if(!xf)continue;
   const off=xf.getElementsByTagNameNS('*','off')[0],ext=xf.getElementsByTagNameNS('*','ext')[0];
   if(!off||!ext)continue; off.setAttribute('x',String(b[0]));off.setAttribute('y',String(b[1]));ext.setAttribute('cx',String(b[2]));ext.setAttribute('cy',String(b[3]));xf.setAttribute('rot',String((b[4]%21600000+21600000)%21600000));
  }
  f[1]=enc.encode(new XMLSerializer().serializeToString(d))
 }

 return new Uint8Array(await zip(files).arrayBuffer());
}

/* Only the exact historical cover text is eligible for this one-time migration. */
export async function migrateCoverTitle(source){
 const fs=await unzip(source.buffer.slice(source.byteOffset,source.byteOffset+source.byteLength));
 const f=fs.find(x=>x[0]==='ppt/slides/slide1.xml');
 if(!f)throw Error('PPTX 缺少封面');
 const d=new DOMParser().parseFromString(txt.decode(f[1]),'application/xml');
 const a='http://schemas.openxmlformats.org/drawingml/2006/main';
 const p='http://schemas.openxmlformats.org/presentationml/2006/main';
 const old=['10 MW级预应力分节混合塔架','风震响应及干接缝验算边界研究'];
 const next=['风与地震作用下10 MW级陆上风力机','预应力混凝土—钢混合塔架动力响应研究'];
 const shape=[...d.getElementsByTagNameNS(p,'sp')].map(s=>[...s.getElementsByTagNameNS(a,'t')]).filter(ts=>ts.map(t=>t.textContent).join('')===old.join(''));
 if(shape.length!==1||shape[0].length!==2||shape[0].some((t,i)=>t.textContent!==old[i]))return {bytes:source,changed:false};
 shape[0].forEach((t,i)=>t.textContent=next[i]);
 f[1]=enc.encode(new XMLSerializer().serializeToString(d));
 return {bytes:new Uint8Array(await zip(fs).arrayBuffer()),changed:true};
}
