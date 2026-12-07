const enc=new TextEncoder();
const aad=enc.encode('wut-thesis-pptx-v1');
async function key(token){
 const hash=await crypto.subtle.digest('SHA-256',enc.encode('wut-private-pptx:2026-12:'+token));
 return crypto.subtle.importKey('raw',hash,'AES-GCM',false,['encrypt','decrypt']);
}
export async function readEncrypted(token,raw){
 const b=new Uint8Array(raw),k=await key(token);
 if(b.length<29)throw Error('副本文件不完整');
 return new Uint8Array(await crypto.subtle.decrypt({name:'AES-GCM',iv:b.slice(0,12),additionalData:aad},k,b.slice(12)));
}
function draftDB(){return new Promise((res,rej)=>{
 const db=indexedDB.open('ppt-local-private-v1',1);
 db.onupgradeneeded=()=>db.result.createObjectStore('drafts');
 db.onerror=()=>rej(db.error);db.onsuccess=()=>res(db.result)
})}
async function draftID(t){
 return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',enc.encode('local-only-ppt:'+t))).slice(0,16),x=>x.toString(16).padStart(2,'0')).join('')
}
export async function readLocal(t){
 const db=await draftDB(),id=await draftID(t);
 try {const b=await new Promise((res,rej)=>{const q=db.transaction('drafts').objectStore('drafts').get(id);q.onsuccess=()=>res(q.result);q.onerror=()=>rej(q.error)});
 return b?{bytes:await readEncrypted(t,b.enc),time:b.time}:null}
 finally{db.close()}
}
export async function writeLocal(t,b){
 const iv=crypto.getRandomValues(new Uint8Array(12)),k=await key(t);
 const cipher=new Uint8Array(await crypto.subtle.encrypt({name:'AES-GCM',iv,additionalData:aad},k,b));
 const data=new Uint8Array(12+cipher.length);data.set(iv);data.set(cipher,12);
 const db=await draftDB(),id=await draftID(t);
 try{await new Promise((res,rej)=>{const tx=db.transaction('drafts','readwrite');tx.objectStore('drafts').put({enc:data.buffer,time:Date.now()},id);tx.oncomplete=res;tx.onabort=()=>rej(tx.error);tx.onerror=()=>rej(tx.error)})}
 finally{db.close()}
}
