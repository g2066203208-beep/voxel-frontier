export function analyze(manifest,gate,historical,statCSV,native,ewm){
 const parse=s=>{const a=s.trim().split(/\r?\n/).map(x=>x.split(","));return a.slice(1).map(v=>Object.fromEntries(a[0].map((k,i)=>[k,v[i]])))};
 const stats=parse(statCSV);
 const mean=a=>a.reduce((s,x)=>s+x,0)/a.length,sd=a=>Math.sqrt(a.reduce((s,x)=>s+(x-mean(a))**2,0)/(a.length-1));
 const sig=(v,type)=>type==="NTM"?.16*(.75*v+5.6):2*.16*(.072*(10/2+3)*(v/2-4)+10);
 if(manifest.cases.length!==36||gate.cases.length!==36||historical.cases.length!==36||gate.complete_global_six!==0||gate.complete_hub_six!==0||historical.tower_aero!==false||historical.distributed_aero_load_available!==false)throw Error("historical identity");
 const histRows=[],histGroups=[];
 for(const c of manifest.cases){
  const g=gate.cases.find(q=>q.case===c.case_id),h=historical.cases.find(q=>q.case===c.case_id);
  if(!g||!h||g.outb_sha256!==c.outb_sha256||h.outb_sha256!==c.outb_sha256||h.samples!==12001||h.time_start!==100||h.time_end!==700||g.hub_six_complete||g.global_six_complete)throw Error(c.case_id);
  const x=stats.filter(s=>s.case===c.case_id);if(x.length!==13)throw Error("missing statistics "+c.case_id);
  const col=k=>x.find(s=>s.channel===k);
  if(col("Wind1VelX").unit!=="(m/s)"||col("TwrBsMxt").unit!=="(kN-m)"||col("TwrBsMyt").unit!=="(kN-m)"||col("RotThrust").unit!=="(kN)")throw Error("units");
  histRows.push({case:c.case_id,speed_mps:c.speed,wind_type:c.wind_type,seed:c.seed,wind_mean_mps:+col("Wind1VelX").mean,wind_std_mps:+col("Wind1VelX").std,target_sigma_IA_mps:sig(c.speed,c.wind_type),rotor_thrust_abs_peak_kN:+col("RotThrust").abs_peak,base_Mx_abs_peak_MNm:+col("TwrBsMxt").abs_peak/1000,base_My_abs_peak_MNm:+col("TwrBsMyt").abs_peak/1000,blade_root_Mx_abs_peak_MNm:+col("RootMxb1").abs_peak/1000,blade_root_My_abs_peak_MNm:+col("RootMyb1").abs_peak/1000,full_rna_and_tower_load:false})
 }
 for(const v of [9.343881,11.4,19.20214])for(const type of ["NTM","ETM"]){
  const q=histRows.filter(x=>x.speed_mps===v&&x.wind_type===type);if(q.length!==6||new Set(q.map(x=>x.seed)).size!==6)throw Error("seed count");
  for(const k of ["wind_mean_mps","wind_std_mps","rotor_thrust_abs_peak_kN","base_Mx_abs_peak_MNm","base_My_abs_peak_MNm","blade_root_Mx_abs_peak_MNm","blade_root_My_abs_peak_MNm"]){
   const a=q.map(x=>x[k]);histGroups.push({speed_mps:v,wind_type:type,metric:k,samples:6,mean:mean(a),sample_sd:sd(a),min:Math.min(...a),max:Math.max(...a),cv_pct:100*sd(a)/Math.abs(mean(a)),max_seed:q[a.indexOf(Math.max(...a))].seed});
  }
 }
 const target=[];
 for(const v of [9.343881,11.4,15,19.20214,24])for(const type of ["NTM","ETM"]){
  const q=native.cases.find(x=>x.grid===51&&x.speed===v&&x.type===(type==="ETM"?"1ETM":"NTM")),theory=sig(v,type);
  if(q&&Math.abs(q.target_sigma[0]-theory)>1e-9)throw Error("model formula discrepancy");
  target.push({speed_mps:v,wind_type:type,target_sigma_IA_mps:theory,target_I_pct:100*theory/v,modern_manifest_hub_sigma_mps:q?q.hub_std[0]:null,realization_delta_pct:q?100*(q.hub_std[0]/theory-1):null,historical_seeds:histRows.filter(c=>c.speed_mps===v&&c.wind_type===type).length,current_reference_realizations:1,baseline_minimum_for_sampling_only:type==="NTM"&&v>=9.4?15:6,additional_same_model_realizations_to_minimum:type==="NTM"&&v>=9.4?14:5});
 }
 for(const q of ewm){
  const v=q.speed_mps,m=q.raw_openfast_report.metrics.Wind1VelX;
  if(q.samples!==12000||!q.wind_field.same_run_verified||q.wind_field.bts_sha256_before_openfast!==q.wind_field.bts_sha256_after_openfast)throw Error("ewm");
  target.push({speed_mps:v,wind_type:"EWM",target_sigma_IA_mps:.11*v,target_I_pct:11,modern_manifest_hub_sigma_mps:m.std,realization_delta_pct:100*(m.std/(.11*v)-1),historical_seeds:0,current_reference_realizations:1,baseline_minimum_for_sampling_only:6,additional_same_model_realizations_to_minimum:5})
 }
 return {histRows,histGroups,target};
}
