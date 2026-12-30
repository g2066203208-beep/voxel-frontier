"use strict";
(async function registerEdition(){
 const box=document.getElementById("publication-status-note");
 if(!box)return;
 const node=(type,text)=>{const e=document.createElement(type);if(text)e.textContent=text;return e;};
 const link=(target,name,url,download=false)=>{
  const a=node("a",name);a.href=url;
  if(download)a.download=url.split("/").pop();
  else if(/^(https:)|\.pdf$/.test(url)){a.target="_blank";a.rel="noopener";}
  target.append(a);return a;
 };
 try{
  const res=await fetch("./review-status.json?v=V32-20261230",{cache:"no-store"});
  if(!res.ok)throw Error("HTTP "+res.status);
  const data=await res.json(),v=data.revision;
  if(v!=="V32-20261230"||v!==data.download_revision||!data.current_docx_pdf_verified||!data.download_set_verified)throw Error("版本待同步");
  const [pdf,word]=data.downloads;
  const nav=node("nav");nav.setAttribute("aria-label","本版论文阅读与下载");
  for(const file of [pdf,word])if(!file.href.startsWith("./downloads/"+v+"/Thesis.")||file.bytes<=0||!/^[a-f0-9]{64}$/.test(file.sha256))throw Error("文件待同步");
  link(nav,"阅读 PDF · "+data.book.pages+" 页 ↗",pdf.href);
  for(const [file,label] of [[pdf,"下载 PDF"],[word,"下载 Word"]]){
    const a=link(nav,label,file.href,true);a.title=file.detail+" · "+(file.bytes/1048576).toFixed(1)+" MiB";
  }
  link(nav,"图表、公式与文献","./study-v32.html");
  link(nav,"数据与程序 ↗",data.evidence);
  const more=node("details");more.append(node("summary","版本说明与历史稿件"));
  more.append(node("p",v+"　"+data.label_zh+data.limitations.join("")));
  for(const file of [pdf,word])more.append(node("p",file.label+" SHA-256　"+file.sha256));
  link(more,"图件登记","https://github.com/g2066203208-beep/voxel-frontier/blob/6f2d190434a652b4a2ca68ef72d0c3c71cf538b0/research/wind-tower/manuscript-history/2026-12-30-hybrid-tower/source/evidence/figures.csv");link(more,"图源许可","https://github.com/g2066203208-beep/voxel-frontier/blob/6f2d190434a652b4a2ca68ef72d0c3c71cf538b0/research/wind-tower/manuscript-history/2026-12-30-hybrid-tower/source/evidence/illustrations.md");link(more,"引文对照","https://github.com/g2066203208-beep/voxel-frontier/blob/6f2d190434a652b4a2ca68ef72d0c3c71cf538b0/research/wind-tower/manuscript-history/2026-12-30-hybrid-tower/source/evidence/citations.csv");
  more.append(node("p","2026 年 12 月 24 日 V31 在线稿与 12 月 20 日排印件"));
  link(more,"打开 V31","./manuscript-workbench.html?version=v31");
  for(const f of data.historical_downloads)link(more,f.label,f.href,!f.href.endsWith(".pdf"));
  more.append(node("p","旧版资料"));
  link(more,"导师意见记录",data.previous_ledger);link(more,"V31-R52-08 排印版",data.previous_pdf);link(more,"GitHub 研究记录",data.issue);
  box.replaceChildren(nav,more);box.dataset.revision=v;box.dataset.status="ready";
 }catch(error){box.dataset.status="unavailable";box.append(node("p","版本说明暂未载入。"));}
})();
