import fs from "node:fs";
function compute(w,e,s,q){
const csv=x=>x.replace(/^\uFEFF/,"").trim().split(/\r?\n/).slice(1).map(x=>x.split(",")),wr=csv(w),er=csv(e),sp=csv(s).map(r=>r.map(Number)),seis=JSON.parse(q),mean=a=>a.reduce((x,y)=>x+y,0)/a.length,sd=a=>Math.sqrt(a.reduce((x,y)=>x+(y-mean(a))**2,0)/(a.length-1)),env=new Map(er.map(r=>[r[0],Number(r[1])/1000])),wind=[];if(env.size!==36||wr.length!==468||sp.some((v,i)=>v.length!==4||v.some(x=>!Number.isFinite(x))||(i&&v[0]<=sp[i-1][0])))throw Error("source shape");for(const g of ["U09p343881","U11p4","U19p202140"])for(const t of ["NTM","ETM"]){let x=wr.filter(r=>r[0].startsWith(g+"_"+t+"_")&&r[1]==="RotThrust");if(x.length!==6||new Set(x.map(r=>r[0])).size!==6||x.some(r=>!env.has(r[0])))throw Error("pair identity");let a=x.map(r=>+r[3]),b=x.map(r=>+r[7]),c=x.map(r=>env.get(r[0]));wind.push({U:+g.slice(1).replace("p","."),t,n:x.length,meanThrust:mean(a),stdMeanThrust:sd(a),meanPeakThrust:mean(b),stdPeakThrust:sd(b),maxPeakThrust:Math.max(...b),meanPeakMoment:mean(c),stdPeakMoment:sd(c),maxPeakMoment:Math.max(...c),corr:mean(b.map((v,i)=>(v-mean(b))*(c[i]-mean(c))))*b.length/(b.length-1)/sd(b)/sd(c)})}
const interp=(T,k)=>{let i=sp.findIndex(r=>r[0]>=T);if(i<1)throw Error("out of range");let a=sp[i-1],b=sp[i];return a[k]+(b[k]-a[k])*(T-a[0])/(b[0]-a[0]);};
const modal=[.15404,.15457,.52687,.57229].map((f,i)=>{let T=1/f,mean=interp(T,2),target=interp(T,1);return {mode:i+1,f,T,mean,target,error:100*(mean/target-1),Sd:mean/(2*Math.PI*f)**2}});
if(seis.selected.map(x=>x.station).join(",")!=="MODE,FDCS,CIMA,PFAS,CACS,CTS,NNZ")throw Error("suite mismatch");
const scales=[1,2,3,4,6].map(k=>({k,designReferenceG:.05*k,minPGA:Math.min(...seis.selected.map(x=>x.scaled_pga))*k,maxPGA:Math.max(...seis.selected.map(x=>x.scaled_pga))*k,minOriginalScale:Math.min(...seis.selected.map(x=>x.scale))*k,maxOriginalScale:Math.max(...seis.selected.map(x=>x.scale))*k,medianModalDemand:modal.map(x=>x.mean*k)}));
const reduction=[0,1].map(i=>({t:wind[i].t,meanThrustChange:100*(wind[i+4].meanThrust/wind[i+2].meanThrust-1),meanMomentChange:100*(wind[i+4].meanPeakMoment/wind[i+2].meanPeakMoment-1)}));
return {wind,modal,scales,reduction,sp,records:seis.selected.map(x=>({station:x.station,originalPGA:x.pga,scaledPGA:x.scaled_pga,scale:x.scale})),modalStiffnessMassRatio:(.15404/.1361)**2,replicaStiffnessMassRatio:(.13718/.1361)**2,firstModeEquivalentRotorRPM:60*.15404,firstModeEquivalent3PRPM:20*.15404,stress:{lower:Math.abs(137.03-6.97),upper:137.03+6.97,observed:143.10,margin:137.03+6.97-143.10},prob:[20,50,100,475].map(T=>({T,P20:1-(1-1/T)**20}))};
}
const sources={
  "wind": "public/thesis-studio/wind-figures/wind36-review/openfast-36.csv",
  "env": "public/thesis-studio/primary-data/wind-36-envelopes.csv",
  "spectrum": "public/thesis-studio/seismic-archive/v7/suite_spectrum.csv",
  "suite": "public/thesis-studio/seismic-archive/v7/summary.json"
};
const read=k=>fs.readFileSync(sources[k],"utf8");
const d=compute(read("wind"),read("env"),read("spectrum"),read("suite"));
console.log(JSON.stringify(d,null,2));
