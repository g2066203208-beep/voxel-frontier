"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs"),path=require("node:path"),crypto=require("node:crypto");
const prefix="research/wind-tower/experiments/ISSUE52_RIGID_REFERENCE_20261216";
const review="research/wind-tower/reviews/repair-20261217";
const j=p=>JSON.parse(fs.readFileSync(p,"utf8"));
const sha=p=>crypto.createHash("sha256").update(fs.readFileSync(p)).digest("hex");
const summary=j(prefix+"/issue52_stage1_summary.json");
const sens=j(prefix+"/flex_sensitivity_summary.json");
const source="382eaa2c3368242a33648e3ea1b13435e65074ca";
assert.equal(summary.repair_provenance.source_commit,source);
assert.equal(summary.repair_provenance.raw_data_modified,false);
assert.equal(summary.repair_provenance.solver_invoked,false);
assert.equal(summary.runs.length,5);
assert.equal(new Set(summary.runs.map(x=>x.case)).size,5);
const dt01=summary.runs.find(x=>x.case==="FLEX_R5_DT01");
assert.equal(dt01.increments,null,"unverified conflicting count is not guessed");
assert.deepEqual(dt01.reported_increment_counts,{stage_summary:1000,same_ramp_summary:1003});
assert.equal(summary.approval,"ISOLATED_REPORTED_DIAGNOSTICS_ONLY_FULL_TOWER_HOLD");
assert.equal(sha(review+"/source_snapshots/"+source+"/issue52_stage1_summary.json"),summary.repair_provenance.source_summary_sha256);
assert.equal(sha(review+"/source_snapshots/"+source+"/flex_sensitivity_summary.json"),summary.repair_provenance.source_sensitivity_sha256);
const [a,b]=sens.same_ramp_comparison.cases;
const delta=(a,b)=>100*(b-a)/Math.abs(a);
const metrics=sens.same_ramp_comparison.relative_difference_dt005_vs_dt01_percent;
const expected={ctm1_absolute_peak:delta(Math.max(Math.abs(a.ctm1_min_Nm),Math.abs(a.ctm1_max_Nm)),Math.max(Math.abs(b.ctm1_min_Nm),Math.abs(b.ctm1_max_Nm))),ctm1_positive_peak:delta(a.ctm1_max_Nm,b.ctm1_max_Nm),ctm1_peak_to_peak:delta(a.ctm1_max_Nm-a.ctm1_min_Nm,b.ctm1_max_Nm-b.ctm1_min_Nm),ctm1_end_abs:delta(Math.abs(a.ctm1_end_Nm),Math.abs(b.ctm1_end_Nm)),ctm1_last5_rms:delta(a.ctm1_last5_rms_Nm,b.ctm1_last5_rms_Nm),allke_end:delta(a.allke_end_J,b.allke_end_J),allvd_end:delta(a.allvd_end_J,b.allvd_end_J),allwk_end:delta(a.allwk_end_J,b.allwk_end_J)};
for(const [k,v] of Object.entries(expected))assert.ok(Math.abs(metrics[k]-v)<1e-10,k);
assert.equal(sens.acceptance.whole_history_convergence,"not_established");
assert.equal(sens.acceptance.engineering_validation,"HOLD");
const manuscriptPath="public/thesis-studio/editor-data/manuscript-advisor-v31.json";
const manuscript=j(manuscriptPath),before=j(review+"/source_snapshots/manuscript-before-repair.json");
assert.equal(manuscript.online_revision.version,"V31-EVIDENCE-REPAIR-20261217");
assert.equal(manuscript.publication_state.current_docx_pdf_verified,false);
assert.equal(manuscript.publication_state.historical_downloads_are_current,false);
assert.deepEqual(manuscript.chapters.map(x=>x.id),before.chapters.map(x=>x.id));
let blocks=0,figures=0,equations=0,tables=0;
const ids=new Set(),externalFigures=[];
const extension=manuscript.online_revision.native_flange_source_reuse_20261217;
const totalStress=manuscript.online_revision.flange_total_stress_20261217;
const sections=manuscript.online_revision.flange_section_method_20261217;
const returned=manuscript.online_revision.flange_return_20261217;
const inner=manuscript.online_revision.inner_ring_comparison_20261217;
const modalLoads=manuscript.online_revision.modal_loads_20261218;
const approvedAdded=new Set([...(extension?.added_block_ids||[]),...(totalStress?.added_block_ids||[]),...(sections?.added_block_ids||[]),...(returned?.added_block_ids||[]),...(inner?.added_block_ids||[]),...(modalLoads?.added_block_ids||[])]);
if(returned){assert.equal(returned.solver_invoked,false);const a=j(returned.receipt);assert.equal(a.archive_sha256,returned.source_archive_sha256);assert.equal(a.verified_receipt_files.length,18);assert.equal(a.cases.length,3);assert.ok(a.independent_recalculation.every(x=>x.max_component_abs_difference_MPa<1e-8));}
if(sections){assert.equal(sections.solver_invoked,false);assert.equal(sections.new_stress_history_generated,false);const g=j(sections.geometry_receipt);assert.equal(g.lines,16);assert.equal(g.original_ip_samples,96);assert.ok(g.targets.every(p=>p.inside_steel_bottom_projection&&p.inside_bottom_bearing_projection));}
if(totalStress){assert.equal(totalStress.solver_invoked,false);assert.equal(totalStress.raw_stress_history_recomputed,false);const record=j("research/wind-tower/manuscript-history/2026-12-17-flange-total-stress/receipt.json");assert.equal(record.matching_original_and_paired_flange,true);assert.equal(record.material.plastic_table_Pa[0][0],315e6);assert.equal(record.historical_result.reported_total_peak_location,null);assert.equal(record.historical_result.fatigue_hotspot_element,6649);}
if(extension){assert.equal(extension.solver_invoked,false);assert.deepEqual(extension.source_pages,[7,8,9]);}
const assetRoot=path.resolve("public/thesis-studio");
for(let i=0;i<manuscript.chapters.length;i++){
 const c=manuscript.chapters[i],old=before.chapters[i];const oldById=new Map(old.blocks.map(b=>[b.id,b]));assert.equal(c.blocks.length,old.blocks.length+c.blocks.filter(b=>approvedAdded.has(b.id)).length);
 for(let n=0;n<c.blocks.length;n++){
  const b=c.blocks[n],o=oldById.get(b.id);assert.ok(o||approvedAdded.has(b.id),"only source-indexed additions");assert.ok(b.id&&!ids.has(b.id),"unique block IDs");ids.add(b.id);blocks++;
  if(o){for(const key of ["rows","equation_latex","equation_label","figure_asset"]){let expected=o[key];if(key==="rows"&&b.id==="b0228"&&manuscript.online_revision.december_advisor_review_20261218){expected=JSON.parse(JSON.stringify(expected));assert.equal(expected[4][2],"一阶整体刚度吻合较好");expected[4][2]="原型复现模型一阶频率相近";}assert.deepEqual(b[key],expected,b.id+" "+key+" unchanged except documented wording");}}
  else if(b.figure_asset){if(modalLoads?.added_block_ids.includes(b.id)){assert.equal(b.evidence_scope.source_commit,modalLoads.parent_commit);}else if(inner?.added_block_ids.includes(b.id)){assert.equal(b.evidence_scope.source_commit,inner.source_commit);}else if(returned?.added_block_ids.includes(b.id)){assert.equal(b.evidence_scope.source_archive_sha256,returned.source_archive_sha256);}else{assert.equal(b.evidence_scope.source_sha256,extension.source_pdf_sha256);assert.ok(extension.source_pages.includes(b.evidence_scope.source_page));}}
  if(b.figure_asset){
   figures++;
   if(/^https:\/\//i.test(b.figure_asset)){
    const url=new URL(b.figure_asset);assert.equal(url.protocol,"https:");assert.ok(url.hostname);
    externalFigures.push({block:b.id,url:url.href,validation:"Requires actual browser image decode; not a local file"});
   }else{
    assert.ok(b.figure_asset.startsWith("./"),"explicit relative local asset: "+b.figure_asset);
    const local=path.resolve(assetRoot,b.figure_asset);assert.ok(local.startsWith(assetRoot+path.sep),"asset stays in studio");
    assert.ok(fs.existsSync(local),b.figure_asset);
   }
  }
  if(b.equation_latex)equations++;if(b.kind==="table")tables++;
 }
}
const flat=manuscript.chapters.flatMap(x=>x.blocks);const by=id=>flat.find(b=>b.id===id);
assert.ok(by("v36-shaft-limit").text.includes("1.2552%"));
assert.ok(inner&&by("adv31-ch5-4a").text.includes("内环厚度"));
const innerReceipt=j(inner.receipt);assert.equal(innerReceipt.results.length,3);assert.ok(innerReceipt.max_mises_abs_diff_MPa<1e-8&&innerReceipt.max_projection_abs_diff_MPa<1e-6);assert.equal(innerReceipt.results[1].peak_element,5233);assert.ok(by("ir17-conclusion").text.includes("1.231 t"));
assert.ok(by("b0799").text.includes("代表性风震组合作用"));
assert.ok(by("b0830").text.includes("10.1186/s40069-025-00800-5"));
assert.equal(by("v35-full-map").evidence_scope.level,"candidate_external_load_fragments");
const currentReader=fs.readFileSync("public/thesis-studio/current-thesis-reader.js","utf8");
assert.ok(currentReader.includes('const SOURCE="./editor-data/manuscript-advisor-v31.json"'));
assert.ok(currentReader.includes("api.showLegacy=legacyShow"),"historical reader retained");
const editor=fs.readFileSync("public/thesis-studio/manuscript-workbench.js","utf8");
assert.ok(editor.includes("crypto.subtle.digest('SHA-256',sourceBytes)"));
assert.ok(editor.includes("await writeStore('legacy-draft',saved)"),"old local edits preserved rather than overwritten");
const ledger=j(review+"/closure_ledger.json");assert.equal(ledger.formal_submission_ready,false);assert.equal(ledger.findings.length,16);
assert.equal(ledger.manuscript_sha256,extension?extension.parent_manuscript_sha256:sha(manuscriptPath));
assert.equal([...approvedAdded].filter(id=>ids.has(id)).length,approvedAdded.size,"all source-indexed additions are present");
console.log("EXTERNAL_FIGURE_DECODE_REQUIRED",JSON.stringify(externalFigures));
console.log("EVIDENCE_REPAIR_REGRESSION_PASS",JSON.stringify({cases:summary.runs.length,blocks,figures,equations,tables,raw_results_modified:false,full_tower_approved:false}));

const ml=j(modalLoads.receipt);assert.equal(ml.modes,30);assert.equal(ml.RNA_mass_points,155);assert.equal(ml.first_four.length,4);assert.ok(ml.first_four[2].blade_fraction_RNA_translational>.98);assert.ok(by("ml18-table").rows.length===5);console.log("MODAL_LOADS_REUSE_PASS");
