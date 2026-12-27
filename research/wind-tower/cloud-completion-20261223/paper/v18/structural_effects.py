"""Separate elasticity, finite changes, factorial interaction and numerical discrepancy."""
from factor_effects import *
mat=P('../stage2_material_20261227')
def pct(a,b):return 100*(b/a-1)
def structural():
    base=rd(b/'legacy_initial.csv').set_index('model')
    leg=rd(b/'legacy_paired.csv')
    z=rd(b/'legacy_zones.csv')
    check=rd(b/'legacy_I7R.csv')
    assert leg.groupby('case').size().eq(10).all() and len(leg)==100
    assert set(leg['case'])=={'E07','W09','W15','W19','W24','C09','C11','C15','C19','C24'}
    assert abs(pct(leg.A100,leg.IR120)-leg.delta_pct).max()<1.e-6
    fy0=base.loc['A100','fy_MPa'];fy1=base.loc['IR120','fy_MPa'];req=pct(fy0,fy1)
    assert (fy0,fy1)==(315,295)
    cases=[]
    for cid,df in leg.groupby('case'):
        p=df.set_index('metric');q=p.loc['plate_MPa'];o=p.loc['outer_MPa']
        alt=z[z['case']==cid].set_index('zone')
        an,bn=q.A100/fy0,q.IR120/fy1
        d=p.delta_pct
        cases.append(dict(case=cid,load=cid[0],A_plate=q.A100,B_plate=q.IR120,d_plate=d.plate_MPa,
                    A_ratio=an,B_ratio=bn,d_ratio=pct(an,bn),d_ratio_48=pct(alt.loc['all48','Amax_MPa']/fy0,alt.loc['all48','IRmax_MPa']/fy1),
                    stress_drop_needed_pct=req,plate_site_A=q.A_site,plate_site_B=q.IR_site,
                    plateau_target_excess_MPa=q.IR120-q.A100*fy1/fy0,
                    d_outer=d.outer_MPa,d_outer_ratio=pct(o.A100/fy0,o.IR120/fy1),
                    d_outer16=alt.loc['outer16','delta_pct'],d_outer16_dVMtensor=alt.loc['outer16','delta_inc_pct'],
                    d_S01=d.s01_vm_MPa,d_C31_tens=d.c31_Smax_MPa,d_C31_comp=d.c31_Smin_MPa,
                    d_PT=d.pt_force_MN,d_U160=d.Urel_m,d_A160=d.Aabs_mps2))
    table=pd.DataFrame(cases)
    c=check.pivot(index='record',columns='metric',values='delta_pct')
    assert abs(100*((1+c.flange_MPa/100)*fy0/fy1-1)-c.stress_over_yield).max()<1.e-7
    write('structure_tradeoffs',table)
    write('structure_by_load',table.groupby('load',as_index=False)[['d_plate','d_ratio','d_outer','d_S01','d_C31_tens','d_C31_comp','d_PT','d_U160','d_A160']].median())
    pret=rd(b/'pt_sensitivity.csv')
    center=(pret.P101-pret.P99)/(.02*pret.P100)
    assert np.max(abs(center-pret.S_center))<1.e-5
    write('prestress_slopes',pret.loc[pret.metric.isin(['Gravity_PEEQ_peak','Gravity_PT_MN','Gravity_outer_VM_MPa','inner_sample_total_VM_MPa','C31_tension_MPa','C31_compression_MPa','PT_max_MN','S01_VM_MPa','RNA_Urel_m','RNA_Aabs_mps2'])].drop(columns=['fixed_frame_point_S']))
    init=rd(mat/'mat_initial.csv');m0=init[init.step=='Gravity'].set_index('model')
    m=rd(mat/'mat_ratios.csv');allm=rd(mat/'mat_peaks.csv')
    cm=[]
    for step,x in m.groupby('step'):
        i=x[x.zone=='inner'].set_index('model');o=x[x.zone=='outer'].set_index('model')
        a1=i.loc['A100'];b1=i.loc['N100']
        y=allm[allm.step==step].set_index('metric')
        assert np.max(abs(x.ratio-x.total_MPa/x.fy_MPa))<1.e-8
        assert abs(pct(a1.total_MPa,b1.total_MPa)-y.loc['hist48_inner_MPa','change_pct'])<1.e-6
        cm.append(dict(step=step,fy_A=a1.fy_MPa,fy_B=b1.fy_MPa,A_inner_MPa=a1.total_MPa,B_inner_MPa=b1.total_MPa,A_ratio=a1.ratio,B_ratio=b1.ratio,d_ratio=pct(a1.ratio,b1.ratio),d_inner=pct(a1.total_MPa,b1.total_MPa),
              d_outer=pct(o.loc['A100','total_MPa'],o.loc['N100','total_MPa']),d_PT=y.loc['PT_max_MN','change_pct'],d_S01=y.loc['S01_VM_MPa','change_pct'],
              d_C31_tens=y.loc['C31_S1_MPa','change_pct'],d_C31_comp=y.loc['C31_S3_MPa','change_pct'],d_U160=y.loc['RNA_U_m','change_pct']))
    write('material_tradeoffs',cm)
    # Replicate the wind-by-scheme contrast on the one fully crossed seed.
    src=P('paired.json');files[src.name]=hashlib.sha256(src.read_bytes()).hexdigest()
    two=json.loads(src.read_text(encoding='utf-8-sig'))
    d={x['key']:x for x in two['evidence']};grid={}
    for a in d:
        match=re.fullmatch(r'U50_1EWM50_S(\d+)_(Y[PM]8)_(A100|IR120)',a)
        assert match
        seed,yaw,scheme=match.groups()
        grid[int(seed),-8 if 'M' in yaw else 8,scheme]=d[a]
    paired=set((i,j) for i,j,k in grid if k=='IR120')
    for i,j in paired:assert grid[i,j,'IR120']['input']==grid[i,j,'A100']['input']
    valid=[i for i in range(1,7) if all((i,j) in paired for j in [-8,8])]
    assert valid==[1] and len(paired)==3
    assert len({grid[1,j,k]['bts'] for j in [-8,8] for k in ['A100','IR120']})==1
    out=[]
    for key in grid[1,-8,'A100']['peaks']:
        x,y,z,v=[grid[1,j,k]['peaks'][key] for j in (-8,8) for k in ('A100','IR120')]
        dd=(v-z)-(y-x)
        assert abs(dd-two['interaction_plus8_minus_minus8_design_difference_native_units']['1'][key])<1.e-8
        out.append(dict(metric=key,A_minus=x,B_minus=y,A_plus=z,B_plus=v,delta_minus=y-x,delta_plus=v-z,
                        minus_pct=pct(x,y),plus_pct=pct(z,v),difference_in_differences=dd,
                        relative_interaction_pct=pct(y/x,v/z),log_interaction=math.log(v/z)-math.log(y/x)))
    write('wind_design_interaction',out)
    def span(z):
        return [float(min(z)),float(np.median(z)),float(max(z))]
    return dict(legacy_FE21_pairs=len(table),decrease_required_pct=req,absolute_Mises_decrease_n=int(sum(table.d_plate<0)),normalized_increase_n=int(sum(table.d_ratio>0)),
          normalized_increase_subset48_n=int(sum(table.d_ratio_48>0)),d_ratio_pct=span(table.d_ratio),d_ratio_48_pct=span(table.d_ratio_48),
          older7_normalized_increase_n=int(sum(c.stress_over_yield>0)),prior_gravity_mass_pct=pct(*base.mass_kg.loc[['A100','IR120']]),
          d_PE_IR120_pct=pct(*base.PEEQ.loc[['A100','IR120']]),d_PE_N100_pct=pct(*m0.PEEQ_max.loc[['Q355','Q420N']]),
          I8R_input='excluded from FE21 design inference',crossed_50_seed=valid,source_sha256=files)
if __name__=='__main__':
    t=structural();P('structural_evidence.json').write_text(json.dumps(t,indent=2,default=float)+'\n')
    print({k:v for k,v in t.items() if k!='source_sha256'})
