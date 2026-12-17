"use strict";
/* Evidence status is separate from academic body text and historical source lineage. */
(function () {
  async function showPublicationStatus() {
    const host=document.getElementById("thesis-view");
    if(!host||document.getElementById("publication-status-note"))return;
    const box=document.createElement("aside");
    box.id="publication-status-note";
    box.setAttribute("aria-label","论文版本与验收范围");
    box.style.cssText="margin:0 0 1rem;padding:.8rem 1rem;border:1px solid #b9c9c6;border-radius:.5rem;background:#f3f7f5;overflow-wrap:anywhere;font-size:.92rem;line-height:1.65";
    host.prepend(box);
    try {
      const response=await fetch("./review-status.json",{cache:"no-store"});
      if(!response.ok)throw Error("HTTP "+response.status);
      const data=await response.json();
      if(data.status!=="research_working_draft_not_submission_ready"||data.historical_downloads_are_current!==false)throw Error("Unrecognized publication status");
      box.dataset.revision=data.revision;
      const title=document.createElement("strong");
      title.textContent="在线证据修订稿 · 尚非送审定稿";
      const details=document.createElement("details");
      const summary=document.createElement("summary");summary.textContent="版本与结果范围";
      const text=document.createElement("p");text.textContent="本页正文为当前在线工作稿。原Word、PDF和分卷下载保留为历史版本，不包含本轮全部修正；尚未完成对应新版Word/PDF的逐页验收。第五章已纳入三种构造的纯震与附加静力对照；正式非线性及代表组合工况验证另按研究进度完善。";
      text.style.margin=".4rem 0";
      const link=document.createElement("a");link.href=data.issue;link.textContent="GitHub原始证据与整改记录";link.target="_blank";link.rel="noopener noreferrer";
      details.append(summary,text,link);box.append(title,details);
    } catch(error) {
      box.dataset.status="unavailable";
      box.textContent="论文版本状态未能读取；请勿默认历史Word/PDF与当前在线正文完全一致。";
      console.error("PUBLICATION_STATUS_ERROR",error);
    }
  }
  if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",showPublicationStatus,{once:true});
  else showPublicationStatus();
})();
