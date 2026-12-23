import {readFileSync,writeFileSync} from 'node:fs';
function audit(csv,inp100,inp120){
    function coordinates(inp){
        const s=inp.replace(/\r/g,"");
        const part=s.split("*Part, name=CSEG_31\n")[1].split("*End Part")[0];
        const rows=mark=>part.split(mark+"\n")[1].split("*")[0].trim().split("\n").map(l=>l.split(",").map(Number));
        const nodes=Object.fromEntries(rows("*Node").map(x=>[x[0],x.slice(1)]));
        const tr=s.split("*Instance, name=CSEG_31-1, part=CSEG_31\n")[1].split("*End Instance")[0].trim().split(",").map(Number);
        if(tr.length!==3)throw Error("translation");
        const pts=rows("*Element, type=C3D8R").map(e=>{const v=e.slice(1).map(i=>nodes[i]);const x=[0,1,2].map(j=>v.reduce((a,z)=>a+z[j],0)/8+tr[j]);return {id:e[0],x,y:x[1],r:Math.hypot(x[0],x[2]),theta:Math.atan2(x[2],x[0])*180/Math.PI}});
        const y=Math.max(...pts.map(x=>x.y)),top=pts.filter(x=>Math.abs(x.y-y)<1e-7).sort((a,b)=>a.id-b.id);
        if(top.length!==96||Math.abs(y-111.65)>1e-6)throw Error("top");
        const radii=top.map(x=>x.r),mid=(Math.min(...radii)+Math.max(...radii))/2;
        return top.map(x=>({...x,layer:x.r>mid?"outer":"inner"}));
    }
    const coords=coordinates(inp100),other=coordinates(inp120);
    if(JSON.stringify(coords)!==JSON.stringify(other))throw Error("different sample coordinates");
    const raw=csv.trim().split(/\r?\n/).slice(1).map(l=>{const a=l.split(",");return {mm:+a[0],case:a[1],step:a[2],id:+a[3],s22:+a[5]}});
    if(raw.length!==768)throw Error("row count");
    const stat=a=>({n:a.length,min:Math.min(...a),max:Math.max(...a),mean:a.reduce((s,v)=>s+v,0)/a.length});
    const ids=coords.map(q=>q.id),rows=[],summary=[];
    for(const step of ["P","G"]){
        const d=Object.fromEntries(["B100","B120","R100","R120"].map(c=>[c,Object.fromEntries(raw.filter(x=>x.step===step&&x.case===c).map(x=>[x.id,x.s22]))]));
        if(Object.values(d).some(v=>Object.keys(v).length!==96||ids.some(i=>!Number.isFinite(v[i]))))throw Error("unmatched sample");
        for(const x of coords){const [b100,b120,r100,r120]=["B100","B120","R100","R120"].map(c=>d[c][x.id]);rows.push({step,id:x.id,layer:x.layer,r_m:x.r,y_m:x.y,theta_deg:x.theta,b100,b120,r100,r120,deltaB:b100-b120,deltaR:r100-r120,shift100:r100-b100,shift120:r120-b120})}
        for(const layer of ["inner","outer"]){
            const sel=rows.filter(q=>q.step===step&&q.layer===layer);if(sel.length!==48)throw Error("layer count");
            const v=k=>sel.map(q=>q[k]);const st=Object.fromEntries(["b100","b120","r100","r120","deltaB","deltaR","shift100","shift120"].map(k=>[k,stat(v(k))]));
            summary.push({step,layer,stats:st,deltaB_positive:sel.filter(q=>q.deltaB>0).length,deltaR_positive:sel.filter(q=>q.deltaR>0).length,sign_agrees:sel.filter(q=>q.deltaB*q.deltaR>0).length,shift100_gt_thick:sel.filter(q=>Math.abs(q.shift100)>Math.abs(q.deltaB)).length,shift120_gt_thick:sel.filter(q=>Math.abs(q.shift120)>Math.abs(q.deltaB)).length});
        }
    }
    return {rows,summary};
}
const [ring,b100,b120]=process.argv.slice(2); const d=audit(...[ring,b100,b120].map(p=>readFileSync(p,'utf8'))); const keys=Object.keys(d.rows[0]); writeFileSync('ring_point_comparison.csv',keys.join(',')+'\n'+d.rows.map(q=>keys.map(k=>q[k]).join(',')).join('\n')+'\n'); console.log(JSON.stringify(d.summary,null,2));
