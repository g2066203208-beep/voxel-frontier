import React,{useState,useRef,useEffect} from 'react';
import {createRoot} from 'react-dom/client';
import {PptxEditor} from '@pptx-editor.dev/react';
import zhCN from '@pptx-editor.dev/i18n/zh-CN';
import '@pptx-editor.dev/core/styles/editor.css';
import './style.css';
import {migrateLegacy} from './legacy.js';
import {readLocal,readEncrypted} from './static.js';
const t=new URLSearchParams(location.hash.slice(1)).get('edit');
const preferGithub=new URLSearchParams(location.search).get('mode')==='github';
const base='https://wut-thesis-deck-editor.yyh1741222744.chatgpt.site';
const name='武汉理工大学_硕士论文阶段汇报.pptx';
const timeoutMs=12000;
const mime='application/vnd.openxmlformats-officedocument.presentationml.presentation';
async function api(p,{headers={},...opt}={}){
 const r=await fetch(base+p,{signal:AbortSignal.timeout(timeoutMs),...opt,cache:'no-store',referrerPolicy:'no-referrer',credentials:'omit',headers:{Authorization:'Bearer '+t,...headers}});
 if(!r.ok)throw new Error((await r.text())||('HTTP '+r.status));
 return r;
}
const network=e=>e instanceof TypeError||e.name==='TimeoutError'||e.name==='AbortError';
function App(){
 const [state,set]=useState(null),[draftBackup,setDraftBackup]=useState(false),[status,say]=useState('正在读取 PPT…'),[busy,wait]=useState(false),[ready,showReady]=useState(false);
 const editor=useRef(null),change=useRef(0),saved=useRef(0),write=useRef(false),live=useRef(false);
 useEffect(()=>{if(t){load(false,preferGithub);readLocal(t).then(x=>setDraftBackup(!!x)).catch(()=>{});}else say('请打开收到的完整专用链接。');const warn=e=>{if(change.current!==saved.current||write.current){e.preventDefault();e.returnValue=''}};window.addEventListener('beforeunload',warn);return()=>window.removeEventListener('beforeunload',warn)},[]);
 async function openPublished(){
  const raw=await fetch('./origin.enc',{cache:'no-cache',signal:AbortSignal.timeout(timeoutMs),credentials:'omit',referrerPolicy:'no-referrer'});
  if(!raw.ok)throw Error('GitHub HTTP '+raw.status);
  const bytes=await readEncrypted(t,await raw.arrayBuffer());
  change.current=0;saved.current=0;live.current=false;
  set({bytes,readOnly:true});
  say('GitHub 已发布版本（只读）；不包含尚未发布的云端改动。');
 }
 async function load(confirmDiscard=false,githubOnly=false){
  if(confirmDiscard&&change.current!==saved.current&&!window.confirm('重新读取将放弃尚未写入云端的改动。继续吗？'))return;
  wait(true);showReady(false);say('正在读取 PPT…');
  try{
   if(githubOnly){await openPublished();return}
   const file=await api('/api/pptx'),rev=Number(file.headers.get('X-Document-Revision'));
   let bytes,legacyRev=null;
   if(file.status===204){
    const [raw,legacy]=await Promise.all([api('/api/source').then(r=>r.arrayBuffer()),api('/api/deck').then(r=>r.json())]);
    bytes=await migrateLegacy(new Uint8Array(raw),legacy.edits||{},legacy.layout||{});legacyRev=legacy.revision;
   }else bytes=new Uint8Array(await file.arrayBuffer());
   change.current=0;saved.current=0;live.current=false;set({bytes,rev,legacyRev});say(rev?'已打开云端版本 '+rev:'已打开原有云端文稿');
  }catch(e){
   if(!githubOnly&&network(e)&&!state){
    try{await openPublished();return}catch{}
   }
   if(state)showReady(true);
   say(githubOnly?'GitHub 版本无法打开，请检查专用链接或稍后重试。':network(e)?'云端暂时连不上。可点「查看 GitHub 发布版」。':'无法读取云端：'+e.message);
  }finally{wait(false)}
 }
 function onChange(ed){
  const s=ed.snapshot();
  if(s.status==='ready'){showReady(true);if(!live.current){live.current=true;saved.current=s.revision}}
  if(s.status==='ready')change.current=s.revision;
 }
 async function save(download=false){
  if(write.current||(!download&&state?.readOnly))return;
  const bytes=editor.current?.save();if(!bytes){say('还没打开幻灯片，暂时不能保存');return}
  if(download){const a=document.createElement('a');a.download=name;a.href=URL.createObjectURL(new Blob([bytes],{type:mime}));a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000);return}
  write.current=true;wait(true);const stamp=change.current;
  say('正在保存 PPTX 到云端…');
  try{
   const headers={'If-Match':String(state.rev),'Content-Type':mime};
   if(state.legacyRev!==null)headers['X-Legacy-Revision']=String(state.legacyRev);
   const data=await api('/api/pptx',{method:'PUT',headers,body:bytes}).then(r=>r.json());saved.current=stamp;
   set(v=>({...v,rev:data.revision,legacyRev:null}));say('已保存到云端，版本 '+data.revision+(change.current!==stamp?'；有后续未保存改动':''));
  }catch(e){
   say(network(e)?'云端未确认保存，修改仍在本页。不要关闭页面；请重试「保存到云端」。':'没有保存：'+e.message);
  }finally{write.current=false;wait(false)}
 }
 async function backup(){
  const local=await readLocal(t);
  if(!local){say('未找到旧本机草稿');return}
  const a=document.createElement('a');a.download='旧本机草稿_仅作备份.pptx';const url=URL.createObjectURL(new Blob([local.bytes],{type:mime}));a.href=url;a.click();setTimeout(()=>URL.revokeObjectURL(url),2000);
  say('已导出旧草稿备份，云端文稿没有变化');
 }
 return <main className="app-shell"><header className="cloud-bar"><strong>武理工汇报 · PPT 编辑器</strong><span className="status" role="status">{status}</span>{draftBackup&&<button onClick={()=>backup().catch(()=>say("无法读取旧草稿"))} disabled={busy}>导出旧草稿备份</button>}<button onClick={()=>load(true,true)} disabled={!t||busy}>查看 GitHub 发布版</button><button onClick={()=>load(true)} disabled={!t||busy}>打开云端编辑版</button><button onClick={()=>save(true)} disabled={!state||!ready||busy}>下载 PPTX</button><button className="primary" onClick={()=>save(false)} disabled={!state||state.readOnly||!ready||busy}>保存到云端</button></header>
 {state?<div className="editor-stage"><PptxEditor key={state.readOnly?'published':'cloud'} document={state.bytes} mode={state.readOnly?'view':'edit'} ref={editor} menu={!state.readOnly} toolbar={!state.readOnly} locale={zhCN} onChange={onChange} author="协作者"/></div>:<div className="landing">请使用专用链接。另一台电脑不需要注册或登录。</div>}</main>
}
createRoot(document.getElementById('root')).render(<App/>)
