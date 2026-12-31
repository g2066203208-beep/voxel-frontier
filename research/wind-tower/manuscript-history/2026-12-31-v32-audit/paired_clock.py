"""Independent csv + zip checks for the concrete wall change, including output-phase sensitivity.
python paired_clock.py <Release7 evidence directory>
"""
import sys, math, zipfile,io, csv, statistics
from pathlib import Path as P
e=P(sys.argv[1])
def read(name):
    with zipfile.ZipFile(e/(name+'_peaks.zip')) as z:
        return list(csv.DictReader(io.StringIO(z.read('per_frame.csv').decode('utf-8-sig'))))
obs=list(csv.DictReader(open('baseline_peaks.csv',encoding='utf-8-sig')))
assert len(obs)==541
chk=list(csv.DictReader(open('paired_detail.csv',encoding='utf-8')))
def trace(items,metric):
    return [float(x[metric+'_total_MPa']) for x in items[120:]]
def comp(i):
    x=obs[i+120]
    return float(x['t_s'])
limit=0
for model,field in [('F103844','inner'),('STEEL40','S01'),('CONC10','C31'),('GRADE400','S01'),('C31C70','C31')]:
    trial=read(model)
    a=trace(obs,field);b=trace(trial,field)
    f=trace(obs,'outer');g=trace(trial,'outer')
    records=[r for r in chk if r['model']==model]
    assert len(records)==421
    for i,row in enumerate(records):
        assert i+120==int(row['frame'])==int(trial[i+120]['frame'])
        assert abs(float(row['time_s'])-comp(i))<.00001
        estimated=list(map(float,[row[k] for k in ['base_local_MPa','new_local_MPa','change_local_MPa','base_outer_MPa','new_outer_MPa','change_outer_MPa']]))
        t=max(abs(x-y)for x,y in zip(estimated,[a[i],b[i],b[i]-a[i],f[i],g[i],g[i]-f[i]]))
        limit=max(t,limit)
        assert t<1e-8
    if model=='CONC10':c0,c1,f0,f1=a,b,f,g
print('Raw record cross-check',len(chk),limit)
assert max(y-x for x,y in zip(c0,c1))<-.0001
assert sum(y-x>.0001 for x,y in zip(f0,f1))==56
comparisons={'orig_concrete':c0,'orig_flange':f0,'orig_steel':trace(obs,'S01'),'mod_concrete':c1,'mod_flange':f1}
sets=[];selected=[];data=[]
for step in (1,2,4):
    for phase in range(step):
        ids=list(range(phase,421 if step==1 else 420,step))
        assert len(ids)=={1:421,2:210,4:105}[step]
        for reference,y in comparisons.items():
            order=sorted(ids,key=lambda i:-y[i])
            for p in (5,10,20):
                n=math.ceil(p*len(ids)/100)
                chosen=order[:n]
                assert y[chosen[-1]]>y[order[n]]
                hits=[i for i in chosen if c0[i]-c1[i]>.0001 and f1[i]-f0[i]>.0001]
                hits1=[i for i in chosen if c0[i]-c1[i]>.1 and f1[i]-f0[i]>.1]
                if step==1 and p==5:
                    sets.append(set(chosen))
                    for i in chosen:
                        selected.append([reference,i+120,comp(i),y[i],c0[i],c1[i],c1[i]-c0[i],f0[i],f1[i],f1[i]-f0[i]])
                z=[f1[i]-f0[i] for i in chosen]
                d=[c1[i]-c0[i] for i in chosen]
                item=[step*.25,phase*.25,reference,p,len(ids),n,len(hits),len(hits1),min(z),statistics.median(z),max(z),min(d),statistics.median(d),max(d)]
                data.append(item)
assert len(set(sets[0])&set(sets[1]))==22
print('22 set overlap',*[len(a&sets[0]) for a in sets])
for k in comparisons:
    print(k, [(x[0],x[1],x[5],x[6],x[7]) for x in data if x[2]==k and x[3]==5])
for name,cols,tab in [('clock_sensitivity','step_s offset_s rank_by upper_percent available selected opposite opposite_gt_01 outer_min outer_med outer_max C31_min C31_med C31_max',data),
                      ('upper_frames','rank_by frame time_s rank_value_MPa orig_concrete new_concrete change_concrete orig_outer new_outer change_outer',selected)]:
    with open(name+'.csv','w',newline='',encoding='utf-8') as file:
        w=csv.writer(file,lineterminator='\n')
        w.writerow(cols.split());w.writerows(tab)
