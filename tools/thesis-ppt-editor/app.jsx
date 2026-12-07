import React,{useState,useRef,useEffect} from 'react';
import {createRoot} from 'react-dom/client';
import {PptxEditor} from '@pptx-editor.dev/react';
import zhCN from '@pptx-editor.dev/i18n/zh-CN';
import '@pptx-editor.dev/core/styles/editor.css';
import './style.css';
import {migrateLegacy} from './legacy.js';
import {readLocal} from './static.js';
const t=new URLSearchParams(location.hash.slice(1)).get('edit');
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
 const [state,set]=useState(null),[draftBackup,setDraftBackup]=useState(false),[status,say]=useState('正在读取云端 PPT…'),[busy,wait]=useState(false),[ready,showReady]=useState(false);
 const editor=useRef(null),change=useRef(0),saved=useRef(0),write=useRef(false),live=useRef(false);
 useEffect(()=>{if(t){load();readLocal(t).then(x=>setDraftBackup(!!x)).catch(()=>{});}else say('请打开收到的完整专用链接。');const warn=e=>{if(change.current!==saved.current||write.current){e.preventDefault();e.returnValue=''}};window.addEventListener('beforeunload',warn);return()=>window.removeEventListener('beforeunload',warn)},[]);
 async function load(confirmDiscard=false){
  if(confirmDiscard&&change.current!==saved.current&&!window.confirm('重新读取将放弃尚未写入云端的改动。继续吗？'))return;
  wait(true);showReady(false);say('正在读取 PPT…');
  try{
   const file=await api('/api/pptx'),rev=Number(file.headers.get('X-Document-Revision'));
   let bytes,legacyRev=null;
   if(file.status===204){
    const [raw,legacy]=await Promise.all([api('/api/source').then(r=>r.arrayBuffer()),api('/api/deck').then(r=>r.json())]);
    bytes=await migrateLegacy(new Uint8Array(raw),legacy.edits||{},legacy.layout||{});legacyRev=legacy.revision;
   }else bytes=new Uint8Array(await file.arrayBuffer());
   change.current=0;saved.current=0;live.current=false;set({bytes,rev,legacyRev});say(rev?'已打开云端版本 '+rev:'已打开原有云端文稿');
  }catch(e){
   say(network(e)?'无法连接云端，未打开其他副本。请稍后点「重读云端」。':'无法读取云端：'+e.message);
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
 return <main className="app-shell"><header className="cloud-bar"><strong>武理工汇报 · PPT 编辑器</strong><span className="status" role="status">{status}</span>{draftBackup&&<button onClick={()=>backup().catch(()=>say("无法读取旧草稿"))} disabled={busy}>导出旧草稿备份</button>}<button onClick={()=>load(true)} disabled={!t||busy}>重读云端</button><button onClick={()=>save(true)} disabled={!state||!ready||busy}>下载 PPTX</button><button className="primary" onClick={()=>save(false)} disabled={!state||!ready||busy}>保存到云端</button></header>
 {state?<div className="editor-stage"><PptxEditor document={state.bytes} mode="edit" ref={editor} menu toolbar locale={zhCN} onChange={onChange} author="协作者"/></div>:<div className="landing">请使用专用链接。另一台电脑不需要注册或登录。</div>}</main>
}
createRoot(document.getElementById('root')).render(<App/>)
