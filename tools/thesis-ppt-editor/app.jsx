import React,{useState,useRef,useEffect} from 'react';
import {createRoot} from 'react-dom/client';
import {PptxEditor} from '@pptx-editor.dev/react';
import zhCN from '@pptx-editor.dev/i18n/zh-CN';
import '@pptx-editor.dev/core/styles/editor.css';
import './style.css';
import {migrateLegacy} from './legacy.js';
import {readEncrypted,readLocal,writeLocal} from './static.js';
const t=new URLSearchParams(location.hash.slice(1)).get('edit');
const base='https://wut-thesis-deck-editor.yyh1741222744.chatgpt.site';
const name='武汉理工大学_硕士论文阶段汇报.pptx';
const timeoutMs=4200;
const mime='application/vnd.openxmlformats-officedocument.presentationml.presentation';
async function api(p,{headers={},...opt}={}){
 const r=await fetch(base+p,{signal:AbortSignal.timeout(timeoutMs),...opt,cache:'no-store',referrerPolicy:'no-referrer',credentials:'omit',headers:{Authorization:'Bearer '+t,...headers}});
 if(!r.ok)throw new Error((await r.text())||('HTTP '+r.status));
 return r;
}
function App(){
 const [state,set]=useState(null),[status,say]=useState('正在读取云端 PPT…'),[busy,wait]=useState(false),[ready,showReady]=useState(false);
 const picker=useRef(null),editor=useRef(null),change=useRef(0),saved=useRef(0),write=useRef(false),live=useRef(false);
 useEffect(()=>{if(t)load();else say('请打开收到的完整专用链接。');const warn=e=>{if(change.current!==saved.current||write.current){e.preventDefault();e.returnValue=''}};window.addEventListener('beforeunload',warn);return()=>window.removeEventListener('beforeunload',warn)},[]);
 async function load(confirmDiscard=false){
  if(confirmDiscard&&change.current!==saved.current&&!window.confirm('重新读取将放弃尚未写入云端的改动。继续吗？'))return;
  wait(true);showReady(false);say('正在读取 PPT…');
  if(!confirmDiscard){
   const local=await readLocal(t).catch(()=>null);
   if(local){change.current=0;saved.current=0;live.current=false;set({bytes:local.bytes,local:true,rev:null});say('已恢复本机草稿 · 未同步到其他电脑');wait(false);return}
  }
  try{
   if(!confirmDiscard&&new URLSearchParams(location.search).get('mode')==='github')throw Error('使用 GitHub 直读模式');
   const file=await api('/api/pptx'),rev=Number(file.headers.get('X-Document-Revision'));
   let bytes,legacyRev=null;
   if(file.status===204){
    const [raw,legacy]=await Promise.all([api('/api/source').then(r=>r.arrayBuffer()),api('/api/deck').then(r=>r.json())]);
    bytes=await migrateLegacy(new Uint8Array(raw),legacy.edits||{},legacy.layout||{});legacyRev=legacy.revision;
   }else bytes=new Uint8Array(await file.arrayBuffer());
   change.current=0;saved.current=0;live.current=false;set({bytes,rev,legacyRev});say(rev?'已打开云端版本 '+rev:'已打开原有云端文稿');
  }catch(e){
   try{
    const r=await fetch(new URL('./origin.enc',location.href),{cache:'no-cache',referrerPolicy:'no-referrer',signal:AbortSignal.timeout(15000)});
    if(!r.ok)throw Error('GitHub 副本暂时无法读取');
    const bytes=await readEncrypted(t,await r.arrayBuffer());
    change.current=0;saved.current=0;live.current=false;set({bytes,local:true,rev:null});
    say('已从 GitHub 打开发布副本 · 当前仅能保存到本机');
   }catch(err){say('无法读取文稿；可打开手头的 PPTX 继续编辑。'+(err.name==='OperationError'?'请核对是否使用完整专用链接。':''))}
  }finally{wait(false)}
 }
 function onChange(ed){
  const s=ed.snapshot();
  if(s.status==='ready'){showReady(true);if(!live.current){live.current=true;saved.current=s.revision}}
  if(s.status==='ready')change.current=s.revision;
 }
 async function save(download=false){
  if(write.current)return;
  const bytes=editor.current?.save();if(!bytes){say('还没打开幻灯片，暂时不能保存');return}
  if(download){const a=document.createElement('a');a.download=name;a.href=URL.createObjectURL(new Blob([bytes],{type:mime}));a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000);return}
  write.current=true;wait(true);const stamp=change.current;
  if(state.local){
   if(!t){say('请下载 PPTX；没有专用链接时本机不建立云稿草稿');write.current=false;wait(false);return}
   try{await writeLocal(t,bytes);saved.current=stamp;say('已保存到这台电脑 · 未同步到其他电脑')}
   catch(e){say('本机保存不可用，请点「下载 PPTX」保留改动')}
   finally{write.current=false;wait(false)}return
  }
  say('正在保存 PPTX 到云端…');
  try{
   const headers={'If-Match':String(state.rev),'Content-Type':mime};
   if(state.legacyRev!==null)headers['X-Legacy-Revision']=String(state.legacyRev);
   const data=await api('/api/pptx',{method:'PUT',headers,body:bytes}).then(r=>r.json());saved.current=stamp;
   set(v=>({...v,rev:data.revision,legacyRev:null}));say('已保存到云端，版本 '+data.revision+(change.current!==stamp?'；有后续未保存改动':''));
  }catch(e){
   if(e instanceof TypeError||e.name==='TimeoutError'||e.name==='AbortError'){
     try{await writeLocal(t,bytes);saved.current=stamp;set(v=>({...v,local:true}));say('云端未确认；已存到这台电脑，未同步')}
     catch(_){say('云端未确认；请点「下载 PPTX」保留改动')}
   }else say('没有保存：'+e.message+'。可先下载 PPTX 保留当前改动。')
  }finally{write.current=false;wait(false)}
 }
 async function openDevice(e){
  const f=e.target.files?.[0];e.target.value='';if(!f)return;
  if(!/\.pptx$/i.test(f.name)){say('请选择 .pptx 文件');return}
  if(change.current!==saved.current&&!confirm('将放弃当前尚未保存到本机或云端的修改，继续吗？'))return;
  try{const bytes=new Uint8Array(await f.arrayBuffer());change.current=0;saved.current=0;live.current=false;showReady(false);set({bytes,local:true,rev:null});say('已打开本机 PPTX · 未同步')}
  catch(e){say('无法打开这个文件')}
 }
 return <main className="app-shell"><header className="cloud-bar"><strong>武理工汇报 · PPT 编辑器</strong><span className="status" role="status">{status}</span><input type="file" hidden ref={picker} accept=".pptx" onChange={openDevice}/><button onClick={()=>picker.current.click()} disabled={busy}>打开本机 PPTX</button><button onClick={()=>load(true)} disabled={!t||busy}>重读云端</button><button onClick={()=>save(true)} disabled={!state||!ready||busy}>下载 PPTX</button><button className="primary" onClick={()=>save(false)} disabled={!state||!ready||busy}>{state?.local?'保存到本机':'保存到云端'}</button></header>
 {state?<div className="editor-stage"><PptxEditor document={state.bytes} mode="edit" ref={editor} menu toolbar locale={zhCN} onChange={onChange} author="协作者"/></div>:<div className="landing">请使用专用链接。另一台电脑不需要注册或登录。</div>}</main>
}
createRoot(document.getElementById('root')).render(<App/>)
