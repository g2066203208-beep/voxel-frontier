export function analyze(files,cases){
 const parse=s=>{const v=s.replace(/^\uFEFF/,"").trim().split(/\r?\n/).map(l=>l.split(","));return v.slice(1).map(x=>Object.fromEntries(v[0].map((k,i)=>[k,x[i]])))};
 const keys=["plate_MPa","outer_MPa","s01_vm_MPa","c31_Smax_MPa","c31_Smin_MPa","pt_dS11_max_MPa","pt_dS11_min_MPa"];
 const path=(c,m)=>c==="W11"?`rated/results/${m}_wind_check.csv`:["C11","F11"].includes(c)?`rated/results/${m}_${c}_frames.csv`:`${["W15","W24","C15","C24"].includes(c)?"resultsB":"resultsA"}/${m}_${c}_fields.csv`;
 const w=files["paper/v16/crown/wind11.csv"]?parse(files["paper/v16/crown/wind11.csv"]):[];
 const eps=1e-6,cmp=(x,y)=>y-x>eps?"increase":x-y>eps?"decrease":"equal";
 const maxrow=(a,k)=>a.reduce((x,y)=>Math.abs(y[k])>Math.abs(x[k])?y:x);
 const zone=r=>r===null?"unknown":r>=2.35?"outer":r>=1.70&&r<=1.80?"inner_transfer_band":"other";
 const summary=[],pairs=[],peaks=[];
 function load(c,m){
   const offset=c==="E07"?0:30;
   const src=parse(files[path(c,m)]).filter(q=>+q.t_s>=offset);
   if(src.length!==250)throw Error(c+" count "+src.length);
   return src.map((z,i)=>{
    const t=+z.t_s,phase=t-offset,expected=i===249?248.995:i;
    if(Math.abs(phase-expected)>3e-5)throw Error("time "+c+" "+phase);
    let q=z;
    if(c==="W11"){const v=w.find(v=>+v.mm===m&&Math.abs(+v.t_s-t)<1e-7);if(!v)throw Error("missing wind neighbor");q={...z,...v,plate_MPa:z.wind_MPa,plate_site:z.wind_ip,outer_MPa:z.wind_outer_MPa}}
    const out={t,phase,plate_site:q.plate_site,plate_r_m:q.plate_r_m?+q.plate_r_m:null,outer_site:q.outer_site||null};
    for(const k of keys){out[k]=+q[k];if(!Number.isFinite(out[k]))throw Error("missing "+c+" "+k)}
    return out;
   })
 }
 for(const c of cases){
  const a=load(c,100),b=load(c,120),group=c.startsWith("W")?"wind":c==="E07"?"earthquake":"combined",local=[];
  for(const k of keys){const x=maxrow(a,k),y=maxrow(b,k);peaks.push({case:c,group,metric:k,peak100:x[k],peak120:y[k],t100_s:x.t,t120_s:y.t,change_abs_pct:100*(Math.abs(y[k])/Math.abs(x[k])-1),site100:k==="plate_MPa"?x.plate_site:k==="outer_MPa"?x.outer_site:null,site120:k==="plate_MPa"?y.plate_site:k==="outer_MPa"?y.outer_site:null})}
  for(let i=0;i<250;i++){
   const x=a[i],y=b[i];if(Math.abs(x.phase-y.phase)>1e-7)throw Error("paired phase");
   const o={case:c,group,phase_s:x.phase,t_s:x.t,plate100:x.plate_MPa,plate120:y.plate_MPa,outer100:x.outer_MPa,outer120:y.outer_MPa,ratio100:x.plate_MPa/315,ratio120:y.plate_MPa/295,site100:x.plate_site,site120:y.plate_site,r100_m:x.plate_r_m,r120_m:y.plate_r_m,zone100:zone(x.plate_r_m),zone120:zone(y.plate_r_m),steel100:x.s01_vm_MPa,steel120:y.s01_vm_MPa,crown100:x.c31_Smax_MPa,crown120:y.c31_Smax_MPa,pt100:x.pt_dS11_max_MPa,pt120:y.pt_dS11_max_MPa};
   o.plate_drop_pct=100*(1-o.plate120/o.plate100);o.outer_change_pct=100*(o.outer120/o.outer100-1);pairs.push(o);local.push(o)
  }
  const pa=maxrow(a,"plate_MPa"),pb=maxrow(b,"plate_MPa"),count=f=>local.filter(f).length,peak=(x,k)=>maxrow(x,k)[k];
  const row={case:c,group,source:c==="W11"?"signed_linear_reconstruction":"independent_modal_step",paired_frames:250,plate100:pa.plate_MPa,plate120:pb.plate_MPa,plate_drop_pct:100*(1-pb.plate_MPa/pa.plate_MPa),peak_ratio100:pa.plate_MPa/315,peak_ratio120:pb.plate_MPa/295,outer_change_pct:100*(peak(b,"outer_MPa")/peak(a,"outer_MPa")-1),crown_change_pct:100*(peak(b,"c31_Smax_MPa")/peak(a,"c31_Smax_MPa")-1),steel_change_pct:100*(peak(b,"s01_vm_MPa")/peak(a,"s01_vm_MPa")-1),tendon_change_pct:100*(peak(b,"pt_dS11_max_MPa")/peak(a,"pt_dS11_max_MPa")-1),peak_plate_site100:pa.plate_site,peak_plate_site120:pb.plate_site,peak_plate_r100_m:pa.plate_r_m,peak_plate_r120_m:pb.plate_r_m,peak_crown_lag100_s:maxrow(a,"c31_Smax_MPa").t-pa.t,peak_crown_lag120_s:maxrow(b,"c31_Smax_MPa").t-pb.t};
  row.plate_lower=count(q=>cmp(q.plate100,q.plate120)==="decrease");
  row.outer_higher=count(q=>cmp(q.outer100,q.outer120)==="increase");
  row.plate_lower_outer_higher=count(q=>cmp(q.plate100,q.plate120)==="decrease"&&cmp(q.outer100,q.outer120)==="increase");
  row.ratio_higher=count(q=>cmp(q.ratio100,q.ratio120)==="increase");row.ratio_lower=count(q=>cmp(q.ratio100,q.ratio120)==="decrease");row.ratio_equal=250-row.ratio_higher-row.ratio_lower;
  row.crown_lower=count(q=>cmp(q.crown100,q.crown120)==="decrease");row.steel_lower=count(q=>cmp(q.steel100,q.steel120)==="decrease");row.pt_higher=count(q=>cmp(q.pt100,q.pt120)==="increase");
  row.site_changed=count(q=>q.site100!==q.site120);row.zone_known=count(q=>q.zone100!=="unknown"&&q.zone120!=="unknown");row.zone_changed=count(q=>q.zone100!=="unknown"&&q.zone120!=="unknown"&&q.zone100!==q.zone120);
  row.zone_inner100=count(q=>q.zone100==="inner_transfer_band");row.zone_inner120=count(q=>q.zone120==="inner_transfer_band");row.zone_outer100=count(q=>q.zone100==="outer");row.zone_outer120=count(q=>q.zone120==="outer");
  row.over_nominal100=count(q=>q.ratio100>1+eps);row.over_nominal120=count(q=>q.ratio120>1+eps);
  summary.push(row)
 }
 return {summary,pairs,peaks}
}
