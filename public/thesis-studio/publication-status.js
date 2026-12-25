"use strict";
(async function loadDownloads(){
  const box = document.getElementById("publication-status-note");
  if (!box) return;
  const el = (tag, text) => {
    const element = document.createElement(tag);
    if (text) element.textContent = text;
    return element;
  };
  try {
    const res = await fetch("./review-status.json", {cache:"no-store"});
    if (!res.ok) throw Error("HTTP " + res.status);
    const data = await res.json();
    if (data.revision !== "V31-R52-09-T2" || data.download_revision !== "V31-R52-09" || !data.download_set_verified || data.downloads?.length !== 5)
      throw Error("Version mismatch");
    box.dataset.revision = data.revision;
    const nav = el("nav");
    nav.setAttribute("aria-label","论文及汇报材料");
    for (const file of data.downloads) {
      if (!file.href.startsWith("./downloads/" + data.download_revision + "/")) throw Error("Path mismatch");
      const a = el("a", file.label);
      a.href = file.href;
      a.title = file.detail + " · " + (file.bytes/1048576).toFixed(2) + " MB";
      if (file.href.endsWith(".pdf")) {a.target="_blank";a.rel="noopener";}
      else a.download = file.href.split("/").pop();
      if (file.label === "论文 PDF") a.append(el("span", " · "+file.detail));
      nav.append(a);
    }
    const detail = el("details");
    detail.append(el("summary", "版本与核查记录"));
    detail.append(el("p",data.revision+"　"+data.label_zh+" "+data.limitations.join("")));
    for (const [href, title] of [
      [data.evidence,"本次研究与论文材料"],
      [data.previous_ledger,"原导师意见台账（V31-R52-08，46 条）"],
      [data.previous_pdf,"上版论文 PDF（V31-R52-08）"],
      [data.issue,"GitHub 讨论记录"]
    ]) {
      const a = el("a", title);
      a.href=href;a.rel="noopener";a.target="_blank";detail.append(a);
    }
    box.replaceChildren(el("p","当前在线稿已统一数字显示精度；下列为2026年12月20日 V31-R52-09 旧题名排印件。"),nav,detail);
  } catch (err) {
    box.dataset.status="unavailable";
    const a=el("a","查看 GitHub 交付记录");
    a.href="https://github.com/g2066203208-beep/voxel-frontier/issues/52";
    box.replaceChildren("版本信息暂未同步。",a);
  }
})();
