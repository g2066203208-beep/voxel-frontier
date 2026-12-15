import {execFileSync} from "node:child_process";
function compute(input){
const csv=s=>{let rows=s.trim().split(/\r?\n/).map(x=>x.split(","));let h=rows.shift();if(rows.some(x=>x.length!==h.length))throw Error("csv width");return rows.map(r=>Object.fromEntries(h.map((k,i)=>[k,r[i]])))};
const [G,L,W,E,B,B2,RNA]=input.map(csv),by=new Map(G.map(x=>[x.segment,x]));if(G.length!==31||L.length!==31||by.size!==31||new Set(L.map(x=>x.segment)).size!==31)throw Error("segment count");let sections=L.map(x=>{let g=by.get(x.segment);if(!g||x.case!=="U09p343881_ETM_S06"||+x.sample_count!==12001)throw Error("case identity");let D=+g.D_outer_m,d=+g.D_inner_m,z=+x.gage_z_m,zc=+g.z_center_m;if(!(D>d&&d>0&&z>=+g.z_bottom_m&&z<=+g.z_top_m))throw Error("geometry");let A=Math.PI/4*(D**2-d**2),I=Math.PI/64*(D**4-d**4),Z=2*I/D;let row={seg:x.segment,z,zc,D,d,A,I,Z};for(let c of ["M","V","T","N"]){let N=+x[c+"_control_N_kN"],M=+x[c+"_control_M_kNm"],V=+x[c+"_control_V_kN"],T=+x[c+"_control_T_kNm"],time=+x[c+"_control_time_s"];if(![N,M,V,T,time].every(Number.isFinite))throw Error("action numeric");row[c]={N,M,V,T,time,bending:M/Z/1000,compression:N/A/1000,nominalTension:(M/Z-N/A)/1000,torsion:T/(2*Z)/1000}}return row});
let wind=[];for(let u of ["U09p343881","U11p4","U19p202140"])for(let type of ["NTM","ETM"]){let rows=W.filter(x=>x.case.startsWith(u+"_"+type+"_"));let v={u:+u.slice(1).replace("p","."),type};for(let k of ["RotSpeed","BldPitch1","GenPwr","RtAeroCt","Wind1VelX"]){let z=rows.filter(x=>x.channel===k);if(z.length!==6||new Set(z.map(x=>x.case)).size!==6)throw Error("wind group");v[k]={n:z.length,mean:z.reduce((a,b)=>a+ +b.mean,0)/6,min:Math.min(...z.map(x=>+x.min)),max:Math.max(...z.map(x=>+x.max))}}wind.push(v)}
let total=E.reduce((a,b)=>a+ +b.hours,0),bins=[];for(let [lo,hi] of [[0,4],[4,9],[9,12],[12,20],[20,25],[25,Infinity]]){let n=E.filter(x=>+x.bin_lower_mps>=lo&&+x.bin_lower_mps<hi).reduce((a,b)=>a+ +b.hours,0);bins.push({lo,hi:Number.isFinite(hi)?hi:null,hours:n,q:n/total,p20_475:-Math.expm1(-20/475*n/total)})}if(bins.reduce((a,b)=>a+b.hours,0)!==total)throw Error("bins incomplete");
const maxB=sections.reduce((a,b)=>b.M.bending>a.M.bending?b:a),maxT=sections.reduce((a,b)=>b.T.torsion>a.T.torsion?b:a);const models=[...B,...B2].map(x=>({model:x.model,stiffness:+x.lateral_kN_m,f1:+x.f1_Hz,mac:+x.MAC,mass:+x.modal_mass_kg}));const rna=RNA.map(x=>({group:x.group,mass:+x.actual_kg,delta:+x.difference_kg}));return {sections,wind,total,bins,models,rna,maxB:maxB.seg,maxT:maxT.seg,maxOffset:Math.max(...sections.map(x=>Math.abs(x.z-x.zc))),f1GravityChange:100*(models[1].f1/models[0].f1-1),stiffnessGravityChange:100*(models[1].stiffness/models[0].stiffness-1)}}
const sources=[
  {
    "path": "research/wind-tower/experiments/T071/T071_31SEG_GEOMETRY_REBAR_BASELINE.csv",
    "ref": "60036eacd08f0f2a1d82b880f01dbc2030adf3e3",
    "blob": "dff6e86d822dd5cc7dac971bb093aa6d9b8352dd"
  },
  {
    "path": "research/wind-tower/experiments/T072/T072_U09p343881_ETM_S06_31SEG_SAME_TIME_ACTIONS.csv",
    "ref": "60036eacd08f0f2a1d82b880f01dbc2030adf3e3",
    "blob": "2f78ae6a2e99805297fecef85c119b8cbcbd910d"
  },
  {
    "path": "public/thesis-studio/wind-figures/historical-control/statistics.csv",
    "ref": "6f7637289c28cbacc12db2243b8a6bdd30ac8827",
    "blob": "acba3e31c175b750ea7b2067b183a2f64092e24f"
  },
  {
    "path": "public/thesis-studio/primary-data/era5-wind-bins.csv",
    "ref": "6f7637289c28cbacc12db2243b8a6bdd30ac8827",
    "blob": "1bae743b385d4f24c8b5af3e0b445aae30d40c6f"
  },
  {
    "path": "research/wind-tower/he-response-reproduction/mass-and-stiffness/models.csv",
    "ref": "6f7637289c28cbacc12db2243b8a6bdd30ac8827",
    "blob": "7498e3a41ed31917ca661a0e0f9486fe498d1dfb"
  },
  {
    "path": "research/wind-tower/he-response-reproduction/mass-and-stiffness/alternative.csv",
    "ref": "6f7637289c28cbacc12db2243b8a6bdd30ac8827",
    "blob": "d679e7739c5d21edbb3f1e8cb12d2d3352e8b1ca"
  },
  {
    "path": "research/wind-tower/he-response-reproduction/mass-and-stiffness/rna_mass.csv",
    "ref": "6f7637289c28cbacc12db2243b8a6bdd30ac8827",
    "blob": "d326ced18b255609dfa14748ae2049eaf61f73a0"
  }
];
const inputs=sources.map(x=>execFileSync("git",["show",x.ref+":"+x.path],{encoding:"utf8",maxBuffer:20*1024*1024}));
console.log(JSON.stringify(compute(inputs),null,2));
