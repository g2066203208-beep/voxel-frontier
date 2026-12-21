"""External wind resultants only. Re-read the R4/IR120 input decks and all mapped upper ring loads.
python -B check_wind_moment.py path_to_base_deck_folder path_to_IR120_deck_folder path_to_npz_folder
"""
from pathlib import Path
import csv,hashlib,json,os,re,sys
for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):os.environ[k]='1'
import numpy as np
OUT=Path(__file__).resolve().parent
CENTER=np.array([0.,112.,0.])
def digest(f):
    with f.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def table(name,rows):
    with (OUT/name).open('w',encoding='utf8',newline='') as f:
        o=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');o.writeheader();o.writerows(rows)
def ring_info(s):
    assy=s.split('*Assembly,',1)[1].split('*End Assembly',1)[0]
    rid=re.search(r'(?m)^\*Nset, nset=SET_RNA_RP\n\s*(\d+),',assy)[1]
    node=re.search(r'(?m)^\*Node\n\s*'+rid+r',([^\n]+)',assy)
    rp=np.fromstring(node[1],sep=',')
    assert np.array_equal(rp,[0.,160.,0.])
    rings={}
    for j in range(32,37):
        name='FLANGE_SOLID' if j==32 else f'SSEG_{j-32:02d}'
        part=re.search(r'(?m)^\*Part, name='+name+r'\n\*Node\n([^*]+)',s)[1]
        a=np.fromstring(part.replace('\n',',').rstrip(','),sep=',').reshape(-1,4)
        p=re.search(r'(?m)^\*Instance, name='+name+r'-1, part='+name+r'\n([^\n]+)\n\*End Instance',assy)
        shift=np.fromstring(p[1],sep=',')
        assert shift.size==3
        coords={int(row[0]):row[1:]+shift for row in a}
        for end in ('L','U'):
            key=f'R46_{j:02d}_{end}'
            gen,block=re.search(r'(?m)^\*Nset, nset='+key+r', instance='+name+r'-1(, generate)?\n([^*]+)',assy).groups()
            ids=list(map(int,re.findall(r'\d+',block)))
            if gen:ids=list(range(ids[0],ids[1]+1,ids[2]))
            nodepos=np.array([coords[i] for i in ids])
            assert len(set(ids))==len(ids)==(48 if j==32 else 24)
            assert abs(nodepos[:,1].ptp() if hasattr(nodepos[:,1],'ptp') else np.ptp(nodepos[:,1]))<1e-8
            assert abs(nodepos.mean(0)[[0,2]]).max()<1e-5
            rings[key]=nodepos
    assert len(rings)==10 and abs(rings['R46_32_L'][0,1]-112)<1e-6
    assert abs(rings['R46_36_U'][0,1]-158)<1e-6
    return rp,rings
def read_deck(deck,raw_folder):
    dat=json.loads((deck/'model.json').read_bytes())
    f=deck/'run.inp'
    assert digest(f)==dat['sha256']
    s=f.read_text(encoding='ascii')
    rp,rings=ring_info(s)
    z=dict(input_sha256=digest(f),thickness_mm=dat['thickness_mm'],references={},wind={})
    steps={chunk.split(',',1)[0]:chunk.split('*End Step',1)[0] for chunk in s.split('*Step, name=')[1:]}
    data={}
    for tag in ['V15','V24']:
        item=dat['wind'][tag]
        src=raw_folder/item['source']
        assert digest(src)==item['sha256']
        with np.load(src,allow_pickle=False) as q:
            a=q['values'];names=list(q['names']);t=q['time_s']
            assert q['turbulence']=='NTM' and abs(float(q['speed_mps'])-item['speed'])<1e-7
        wind={}
        for name,chunk in re.findall(r'(?m)^\*Amplitude, name='+tag+r'_(R\w+), time=STEP TIME\n([^*]+)',s):
            pts=np.fromstring(chunk.replace('\n',',').rstrip(','),sep=',').reshape(-1,2)
            assert np.max(abs(pts[:,0]-t[:5581]))<1e-8
            ref=a[names.index(name),:5581]
            assert np.allclose(pts[:,1],ref,rtol=1e-13,atol=1e-10)
            wind[name]=pts[:,1]
        assert set(wind)==set(names) and len(wind)==150
        assert float(item['speed'])==int(tag[1:])
        def cload(step):
            key=step+tag[1:]
            assert '*Modal Dynamic, CONTINUE=NO\n0.005,278.995' in steps[key]
            groups=re.findall(r'(?m)^\*Cload, op=NEW, amplitude='+tag+r'_(\w+)\n(\w+),\s*(\d),\s*([^\n]+)',steps[key])
            assert len(groups)==150 and set(row[0] for row in groups)==set(wind)
            return groups
        records=cload('W');assert records==cload('C')
        rotor_f=np.zeros((5581,3));rotor_m=np.zeros_like(rotor_f)
        tower_f=np.zeros_like(rotor_f);tower_m=np.zeros_like(rotor_f)
        tower_m_origin=np.zeros_like(rotor_f)
        sets={};count=0
        for channel,group,axis_str,coef in records:
            direction=int(axis_str)-1
            value=float(coef)
            if channel.startswith('R55_'):
                assert group=='SET_RNA_RP' and value==1
                assert channel=='R55_RNA_'+'FM'[direction//3]+'XYZ'[direction%3]
                (rotor_f if direction<3 else rotor_m)[:,direction%3]=wind[channel]*value
                count+=1
            elif group in rings:
                nodes=rings[group]
                sign=1 if channel.endswith('_D1') else -1
                assert direction==(2 if sign==1 else 0) and channel==group+('_D1' if sign==1 else '_D3')
                assert abs(sign-value*len(nodes))<2e-6
                # Same load at every node in the set. Sum r x F over nodes then multiply by amplitude.
                axis=np.eye(3)[direction]*value
                moment=np.cross(nodes-CENTER,axis).sum(0)
                tower_f+=wind[channel][:,None]*axis*len(nodes)
                tower_m+=wind[channel][:,None]*moment
                tower_m_origin+=wind[channel][:,None]*np.cross(nodes,axis).sum(0)
                sets[channel]=dict(set=group,axis=direction+1,coefficient=value,count=len(nodes),factor=value*len(nodes),
                                    x_m=nodes[:,0].mean(),y_m=nodes[:,1].mean(),z_m=nodes[:,2].mean())
                count+=1
        assert count==26
        rotor_arm=np.cross(rp-CENTER,rotor_f)
        m=rotor_m+rotor_arm+tower_m
        total_f=rotor_f+tower_f
        closure=m+np.cross(CENTER,total_f)-tower_m_origin-rotor_m-np.cross(rp,rotor_f)
        err=float(np.max(abs(closure)))
        assert err<1e-5
        z['wind'][tag]=dict(speed_mps=item['speed'],npz_sha256=item['sha256'],checked_channels=len(wind),
            points_per_channel=5581,used_channels=count,closure_Nm=err)
        if z['references']:assert z['references']==sets
        z['references']=sets
        data[tag]=np.column_stack((rotor_f,tower_f,rotor_m,rotor_arm,tower_m,m,total_f))/1e6
    return z,data
def stats(key,vals):
    # 0.005 s grid. The last point is interpolated between 278.95 and 279.00.
    indices=np.arange(55800)
    a=indices//10;r=((indices%10)*.1)[:,None]
    rows=vals[a]*(1-r)+vals[a+1]*r
    t=indices*.005
    col=['Fhub','Ftower','Mrp','Marm','Mtower','Mtotal','Ftotal']
    data={name:rows[:,3*i:3*i+3] for i,name in enumerate(col)}
    mag=lambda x:np.hypot(x[:,0],x[:,2])
    m=mag(data['Mtotal'])
    f=mag(data['Ftotal'])
    hub_m=mag(data['Mrp']+data['Marm']);tower_m=mag(data['Mtower'])
    ans=[]
    for lo in [0,6000]:
        j=lo+int(m[lo:].argmax());jf=lo+int(f[lo:].argmax())
        u=data['Mtotal'][j,[0,2]]/m[j]
        proj=lambda n:float(data[n][j,[0,2]]@u)
        assert abs(proj('Mrp')+proj('Marm')+proj('Mtower')-m[j])<1e-10
        ans.append(dict(case=key,start_s=t[lo],end_s=t[-1],samples=len(t)-lo,
            Fhorizontal_peak_MN=f[jf],Fpeak_s=t[jf],Mhorizontal_peak_MNm=m[j],Mpeak_s=t[j],
            Mx_at_peak_MNm=data['Mtotal'][j,0],Mz_at_peak_MNm=data['Mtotal'][j,2],
            rp_projection_MNm=proj('Mrp'),lever_projection_MNm=proj('Marm'),
            tower_projection_MNm=proj('Mtower'),tower_projection_pct=100*proj('Mtower')/m[j],
            rotor_moment_peak_MNm=hub_m[lo:].max(),tower_moment_peak_MNm=tower_m[lo:].max(),
            avg_rotor_alongwind_MN=data['Fhub'][lo:,2].mean(),avg_tower_alongwind_MN=data['Ftower'][lo:,2].mean(),
            mean_Mhorizontal_MNm=m[lo:].mean(),std_Mhorizontal_MNm=m[lo:].std(ddof=1)))
    names=['time_s']+[k+'_'+axis+('_MN' if k[0]=='F' else '_MNm') for k in col for axis in 'xyz']
    sel=np.r_[np.arange(0,len(t),10),len(t)-1]
    np.savetxt(OUT/(key+'.csv'),np.column_stack((t[sel],rows[sel])),header=','.join(names),comments='',fmt='%.12g',delimiter=',')
    return ans
def main():
    a,first=read_deck(Path(sys.argv[1]),Path(sys.argv[3]))
    b,second=read_deck(Path(sys.argv[2]),Path(sys.argv[3]))
    assert [a['thickness_mm'],b['thickness_mm']]==[100,120]
    assert a['references']==b['references'] and a['wind']==b['wind']
    assert all(np.array_equal(first[k],second[k]) for k in first)
    rows=[r for k in first for r in stats(k,first[k])]
    table('results.csv',rows)
    (OUT/'check.json').write_text(json.dumps(dict(reference_m=CENTER.tolist(),base=a,IR120=b,
        equality_of_upper_external_loads=True),indent=2)+'\n',encoding='utf8')
    print(*rows,sep='\n')
if __name__=='__main__':main()
