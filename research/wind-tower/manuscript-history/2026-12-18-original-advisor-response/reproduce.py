"""Reproduce the 2026-12-18 advisor response statistical and linear screening tables.
Run from the repository root with scipy installed. Never invokes Abaqus.
"""
from pathlib import Path
import csv
import json
import math
from scipy.stats import genextreme, gumbel_r

ROOT=Path.cwd()
OUT=ROOT/"research/wind-tower/manuscript-history/2026-12-18-original-advisor-response"
def read_csv(path):
    with (ROOT/path).open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))
def write(name,header,rows):
    with (OUT/name).open("w",encoding="utf-8",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)
annual=read_csv("public/thesis-studio/figure-audit/R53/annual_maxima.csv")
assert len(annual)==21
x=[float(r["u100"]) for r in annual]
c,loc,scale=genextreme.fit(x)
gloc,gscale=gumbel_r.fit(x)
out=[]
for T in (5,10,20,50,100):
    p=1-1/T
    out.append([T,f"{genextreme.ppf(p,c,loc=loc,scale=scale):.8f}",f"{gumbel_r.ppf(p,loc=gloc,scale=gscale):.8f}",f"{1-p**20:.10f}"])
assert abs(float(out[2][1])-16.91)<.12
write("return_levels.csv",["return_years","GEV_100m_hourly_sample_m_s","Gumbel_100m_hourly_sample_m_s","p_exceed_20y"],out)
bins=read_csv("public/thesis-studio/primary-data/era5-wind-bins.csv")
ranges=[(0,4),(4,9),(9,12),(12,20),(20,25),(25,math.inf)]
counts=[sum(int(r["hours"]) for r in bins if lo<=float(r["bin_lower_mps"])<hi) for lo,hi in ranges]
n=sum(counts)
assert n==184080
out=[]
for label,p50 in (("frequent",.632),("design",.1),("rare",.02)):
    rate=-math.log1p(-p50)/50
    for (lo,hi),count in zip(ranges,counts):
        q=count/n
        out.append([label,lo,hi if math.isfinite(hi) else "INF",count,f"{q:.12f}",f"{rate*q:.12f}",f"{-math.expm1(-20*rate*q):.12f}"])
write("conditional_probabilities.csv",["seismic_exceedance_level","wind_lower_m_s","wind_upper_exclusive_m_s","hours","q_hourly_sample","scenario_rate_per_year_assumed","p_at_least_once_20y"],out)
doc=json.loads((ROOT/"public/thesis-studio/editor-data/manuscript-advisor-v31.json").read_text(encoding="utf-8"))
ch=next(c for c in doc["chapters"] if c["id"]=="04")
rows=next(b for b in ch["blocks"] if b["id"]=="deg26-7")["rows"]
base={r[1]:list(map(float,r[2:5])) for r in rows if r[0]=="—"}
receipt=json.loads((ROOT/"research/wind-tower/manuscript-history/2026-12-16-advisor-preparation/seismic-inp/receipt.json").read_text(encoding="utf-8"))
assert receipt["solver_invoked"] is False
records=[r for r in receipt["records"] if r["case"]==r["earthquake"]]
assert len(base)==7 and len(records)==14
out=[]
for r in records:
    eq=r["earthquake"]
    s=r["ratio_from_original_deck"]
    assert abs(s-r["candidate_raw_scale"]/r["original_scale"])<1e-10
    out.append([r["scenario"],eq,f"{s:.10f}",*[f"{v*s:.6f}" for v in base[eq]],"conditional_linear_scaling_of_rounded_table_NOT_native_solver"])
write("linear_seismic_screen.csv",["scenario","record","ratio_to_baseline","linear_displacement_m","linear_absolute_acceleration_m_s2","linear_PT_tensile_increment_MPa","scope"],out)
print("PASS: 21 annual maxima; 184080 background wind samples; 14 linear response estimates. No Abaqus invoked.")
