import React,{useState,useRef,useEffect} from 'react';
import {createRoot} from 'react-dom/client';
import {PptxEditor} from '@pptx-editor.dev/react';
import zhCN from '@pptx-editor.dev/i18n/zh-CN';
import '@pptx-editor.dev/core/styles/editor.css';
import './style.css';
import {migrateCoverTitle} from './legacy.js';
import {readEncrypted} from './static.js';

const repo='g2066203208-beep/voxel-frontier';
const path='public/thesis-studio/ppt-editor/professional/report.pptx';
const base='https://api.github.com/repos/'+repo;
const contents=base+'/contents/'+path;
const mime='application/vnd.openxmlformats-officedocument.presentationml.presentation';
const filename='武汉理工大学_硕士论文阶段汇报.pptx';
const oldKey=new URLSearchParams(location.hash.slice(1)).get('edit');
const decode=s=>Uint8Array.from(atob(s.replace(/\s/g,'')),c=>c.charCodeAt(0));
function encode(b){let s='';for(let i=0;i<b.length;i+=16384)s+=String.fromCharCode(...b.subarray(i,i+16384));return btoa(s)}
async function request(url,key,opt={}){
 const headers={Accept:'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28',...opt.headers};
 if(key)headers.Authorization='Bearer '+key;
 const r=await fetch(url,{...opt,headers,cache:'no-store',credentials:'omit',referrerPolicy:'no-referrer',signal:AbortSignal.timeout(35000)});
 if(!r.ok){const e=Error('GitHub HTTP '+r.status+' '+(await r.json().catch(()=>({}))).message);e.status=r.status;throw e}
 return r.json();
}
async function readCanonical(key){
 let m;try{m=await request(contents+'?ref=main',key)}catch(e){if(e.status===404)return null;throw e}
 if(m.type!=='file'||!m.sha)throw Error('正式文稿路径不是有效文件');
 const blob=await request(base+'/git/blobs/'+m.sha,key);
 if(blob.encoding!=='base64'||!blob.content)throw Error('GitHub 未返回完整 PPTX');
 return {bytes:decode(blob.content),sha:m.sha};
}
function App(){
 const [state,set]=useState(null),[status,say]=useState('正在读取 GitHub 最新版…'),[busy,wait]=useState(false),[ready,showReady]=useState(false),[token,setToken]=useState(''),[auth,showAuth]=useState(false),[generation,bump]=useState(0),[authResult,setAuthResult]=useState('');
 const editor=useRef(null),importer=useRef(null),dirty=useRef(false),last=useRef(null),first=useRef(true),saving=useRef(false);
 const dirtyCheck=()=>!dirty.current||window.confirm('还有未保存的编辑，放弃本地改动？');
 function open(bytes,sha,label){dirty.current=false;last.current=null;first.current=true;showReady(false);set({bytes,sha});bump(x=>x+1);say(label)}
 useEffect(()=>{load();const warn=e=>{if(dirty.current||saving.current){e.preventDefault();e.returnValue=''}};window.addEventListener('beforeunload',warn);return()=>window.removeEventListener('beforeunload',warn)},[]);
 async function load(){
  if(!dirtyCheck())return;wait(true);say('正在读取 GitHub 最新版…');
  try{
   const doc=await readCanonical(token.trim());
   if(doc){open(doc.bytes,doc.sha,'GitHub 最新版 · '+doc.sha.slice(0,8));return}
   if(oldKey){
    const r=await fetch('./origin.enc',{cache:'no-store',credentials:'omit',referrerPolicy:'no-referrer'});
    if(!r.ok)throw Error('旧备份 HTTP '+r.status);
    const source=await readEncrypted(oldKey,await r.arrayBuffer());
    const migrated=await migrateCoverTitle(source);
    open(migrated.bytes,null,'旧发布备份已打开'+(migrated.changed?'，封面题目已更新':'')+'；尚未保存正式 GitHub 文稿');
    return;
   }
   set(null);showReady(false);say('尚未建立正式 GitHub PPTX，请导入原稿');
  }catch(e){say('读取失败：'+e.message+'；可授权后重试或导入 PPTX')}
  finally{wait(false)}
 }
 async function verifyToken(){
  const key=token.trim();
  if(!key){setAuthResult('请先粘贴 GitHub 细粒度访问令牌。');return}
  wait(true);setAuthResult('正在验证令牌…');
  try{
   await request('https://api.github.com/user',key);
   await request(base+'/contents/public/thesis-studio/ppt-editor/professional?ref=main',key);
   setAuthResult('令牌有效，仓库可读取。请关闭本面板，导入 PPTX，再点击“保存到 GitHub”；写入权限以实际保存结果为准。');
   say('令牌验证通过；请导入 PPTX 或编辑后保存');
  }catch(e){setAuthResult('验证失败：'+e.message+'。请检查令牌是否有效及是否选择了 voxel-frontier 仓库。');say('GitHub 凭证验证失败')}
  finally{wait(false)}
 }
 async function importFile(e){
  const file=e.target.files?.[0];e.target.value='';
  if(!file||!dirtyCheck())return;
  wait(true);try{
   const bytes=new Uint8Array(await file.arrayBuffer());
   if(bytes[0]!==80||bytes[1]!==75)throw Error('不是有效 PPTX 文件');
   const current=await readCanonical(token.trim());
   if(current&&!window.confirm('将用导入文件替换当前 GitHub 正式文稿，确认？'))return;
   const migrated=await migrateCoverTitle(bytes);
   open(migrated.bytes,current?.sha??null,'已导入 '+file.name+(migrated.changed?'，封面题目已更新':'')+'；尚未保存到 GitHub');dirty.current=true;
  }catch(e){say('导入失败：'+e.message)}finally{wait(false)}
 }
 function changed(ed){
  const s=ed.snapshot();if(s.status!=='ready')return;
  showReady(true);if(first.current){first.current=false;last.current=s.revision;return}
  if(s.revision!==last.current)dirty.current=true;
  last.current=s.revision;
 }
 async function save(){
  if(saving.current||!state)return;
  if(!token.trim()){showAuth(true);say('请先在本页授权 GitHub 仓库写入权限');return}
  if(!state.sha&&!window.confirm('该仓库为公开仓库。保存后，未加密 PPTX 将可公开读取。确认发布？'))return;
  const raw=editor.current?.save();
  if(!raw){say('编辑器尚未就绪');return}
  const bytes=raw instanceof Uint8Array?raw:new Uint8Array(raw);
  saving.current=true;wait(true);say('正在提交到 GitHub…');
  const rev=last.current;
  try{
   const body={message:'Update thesis presentation from online editor',content:encode(bytes),branch:'main'};
   if(state.sha)body.sha=state.sha;
   const result=await request(contents,token.trim(),{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
   if(!result.content?.sha||!result.commit?.sha)throw Error('GitHub 未返回提交凭证');
   const stamp=result.content.sha;
   set(v=>({...v,sha:stamp}));dirty.current=last.current!==rev;
   say('已保存到 GitHub · '+result.commit.sha.slice(0,8)+(dirty.current?'；仍有未保存编辑':''));
  }catch(e){say('保存失败：'+e.message+'；本地编辑保留。若版本冲突，请先下载备份再重载。')}
  finally{saving.current=false;wait(false)}
 }
 function download(){const raw=editor.current?.save();if(!raw)return;const a=document.createElement('a');a.download=filename;a.href=URL.createObjectURL(new Blob([raw],{type:mime}));a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000)}
 return <main className="app-shell"><header className="cloud-bar"><strong>武理工汇报 · GitHub PPT 编辑器</strong><span className="status" role="status">{status}</span><button onClick={load} disabled={busy}>读取最新版</button><button onClick={()=>importer.current?.click()} disabled={busy}>导入 PPTX</button><input ref={importer} type="file" accept=".pptx" hidden onChange={importFile}/><button onClick={()=>showAuth(v=>!v)} disabled={busy}>{token?'GitHub 凭证设置':'GitHub 授权'}</button><button onClick={download} disabled={!ready||busy}>下载 PPTX</button><button className="primary" onClick={save} disabled={!ready||busy}>保存到 GitHub</button></header>
 {auth&&<section className="auth-panel"><label>GitHub 细粒度访问令牌（仅本次页面会话使用） <input type="password" autoComplete="off" value={token} disabled={busy} onChange={e=>{setToken(e.target.value);setAuthResult('')}} placeholder="仓库 Contents: Read and write"/></label><button className="primary" onClick={verifyToken} disabled={busy||!token.trim()}>验证令牌</button><a href="https://github.com/settings/personal-access-tokens/new" target="_blank" rel="noreferrer">在 GitHub 创建仓库专用授权</a><button disabled={busy} onClick={()=>{setToken('');setAuthResult('');showAuth(false)}}>清除凭证</button><button onClick={()=>showAuth(false)}>关闭</button><p role="status" aria-live="polite">{authResult||'粘贴令牌后点击“验证令牌”。首次发布请导入 PPTX，再点击顶部“保存到 GitHub”。'}</p></section>}
 {state?<div className="editor-stage"><PptxEditor key={generation} document={state.bytes} mode="edit" ref={editor} menu={true} toolbar={true} locale={zhCN} onChange={changed} author="协作者"/></div>:<div className="landing">正式文件：report.pptx。可从 GitHub 直接读取，也可导入现有 PPTX 后授权保存。公开仓库的未加密文件可被其他人读取。</div>}</main>
}
createRoot(document.getElementById('root')).render(<App/>);
