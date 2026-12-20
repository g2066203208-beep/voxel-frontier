"""Matched phase / research-spectrum check using only signed BF8 responses.
No additional native solver calls. Restrict to 1% damping. No seismic intensity inference.
"""
from pathlib import Path
from bf8_pair import np, csv, table, peaks, argparse, json, sha, check, KEYS

def main(home, prior, out, rated):
    check(sha(prior)=='084193f9f5791bafec32bde0902d6cfbab2f94509950bd65539afa608b9e359f','prior archive')
    winds=sorted(home.glob('W_*.npy'))
    check(len(winds)==(2 if rated else 6),'wind count')
    with prior.open(encoding='utf-8-sig') as f:
        rows=[r for r in csv.DictReader(f) if float(r['damping'])==.01]
    ref={(s['scenario'],int(s['onset_s']),s['wind'],s['eq']):s for s in rows}
    check(len(rows)==len(ref)==126,'rated reference rows')
    scenarios={'BASE','K2_CAP3','K4_CAP5'}
    q={e:np.load(home/(e+'.npy'),mmap_mode='r') for e in sorted(set(r['eq'] for r in rows))}
    check(len(q)==7,'earthquakes')
    group=[];diff=[];histories={}
    out.mkdir(parents=True,exist_ok=True)
    for file in winds:
        _,speed,turb=file.stem.split('_')
        ws=np.load(file,mmap_mode='r')
        histories[file.name]=sha(file)
        check(ws.shape==(119991,40),'wind shape')
        for eq,history in q.items():
            for sec in (15,30,60):
                tick=sec*200
                w=ws[tick:tick+len(history)]
                for version in sorted(scenarios):
                    src=ref[version,sec,turb,eq]
                    scale=float(src['scale'])
                    check(all(float(ref[version,t,m,eq]['scale'])==scale for m in ('NTM','1ETM') for t in (15,30,60)), 'scale')
                    y=w+history*scale
                    for window,a in [('event',y),('common',y[:16000])]:
                        values,samples,pt=peaks(a)
                        times=[sec+i/200 for i in samples]
                        rec=dict(scenario=version,scale=scale,speed_mps=speed,turbulence=turb,eq=eq,
                                 onset_s=sec,window=window,end_s=sec+(len(a)-1)/200,
                                 **dict(zip(KEYS,values)),U_time_s=times[0],A_time_s=times[1],
                                 tendon_time_s=times[2],tendon_column_1based=pt)
                        if float(speed)==11.4 and window=='event':
                            diff.extend(abs(float(src[key])/rec[key]-1) for key in KEYS)
                            for key in ('U_time_s','A_time_s','tendon_time_s','tendon_column_1based'):
                                check(abs(float(src[key])-rec[key])<1e-8,'rated peak or strand '+key)
                        group.append(rec)
    check(len(diff)==378 and max(diff)<1e-7,'rated controls')
    env=[]
    for window in ['event','common']:
        for level in sorted(scenarios):
            for onset in (15,30,60):
                sets=[r for r in group if r['scenario']==level and r['window']==window and r['onset_s']==onset]
                check(len(sets)==7*len(winds),'sample count')
                for k in KEYS:
                    r=max(sets,key=lambda r:r[k])
                    b=max(x[k] for x in sets if float(x['speed_mps'])==11.4)
                    env.append(dict(window=window,scenario=level,onset_s=onset,metric=k,
                          speed_mps=r['speed_mps'],turbulence=r['turbulence'],eq=r['eq'],
                          value=r[k],rated_envelope=b,above_rated_pct=100*(r[k]/b-1)))
    table(out/'sensitivity_pairs.csv',group)
    table(out/'sensitivity_envelopes.csv',env)
    count=len(group)//2
    info=dict(fixed_damping=.01,case_count_including_base=count,rated_existing=126,
              new_nonrated_30s_BASE=0 if rated else 28,
              other_nonrated_sensitivity_rows=0 if rated else count-126-28,
              windows_per_pair=2,reference_peaks_checked=len(diff),
              rated_max_relative_difference=max(diff),source_sha256=sha(prior),input_wind=histories,
              input_E={k:sha(home/(k+'.npy')) for k in q},native_solves=0)
    print(count,max(diff))
    (out/'sensitivity.json').write_text(json.dumps(info,indent=2),encoding='utf-8')
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('signed',type=Path)
    ap.add_argument('reference',type=Path)
    ap.add_argument('output',type=Path)
    ap.add_argument('--rated', action='store_true')
    a=ap.parse_args()
    main(a.signed,a.reference,a.output,a.rated)
