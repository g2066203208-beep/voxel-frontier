"""Independent projection from base components, with hub couple and eccentricity decomposition."""
from pathlib import Path
import json,csv,math
p=Path(__file__).resolve().parent
records=json.loads((p/'records.json').read_bytes())
def get(k):
    s=records[k]['raw']['DTU_10MW_RWT.out'].splitlines()
    h=next(x for x in s if x.startswith('Time'))
    return dict(zip(h.split(),map(float,s[-1].split())))
base={(a['case']['yaw_deg'],a['case']['azimuth_deg']):get(k)for k,a in records.items() if a['case']['U_mps']==0}
with (p/'actions.csv').open(encoding='utf8') as f: rows=list(csv.DictReader(f))
output=[]
for row in rows:
    tag=row['tag'];a=get(tag)
    g=float(row['yaw_deg']);t=int(row['azimuth_deg']);z=base[g,t]
    diff=lambda k:(a['TwrBs'+k+'t']-z['TwrBs'+k+'t'])*.001
    mx=diff('My')-112*diff('Fx')+float(row['upper_Mx_MNm'])
    mz=diff('Mx')+112*diff('Fy')
    h=math.hypot(mx,mz)
    err=abs(h-float(row['M_horizontal_MNm']))
    assert err<.000067
    couple=a['RtAeroMxi']*1e-6
    transverse=-(158+2.75+7.1*math.sin(math.radians(5))-112)*a['RtAeroFyi']*1e-6
    offset=-7.1*math.cos(math.radians(5))*math.sin(math.radians(g))*a['RtAeroFzi']*1e-6
    assert abs(couple+transverse+offset-float(row['Mz_MNm']))<1e-10
    output.append(dict(tag=tag,Cd=row['Cd'],from_base_Mx_MNm=mx,from_base_Mz_MNm=mz,from_base_MH_MNm=h,
        error_MH_MNm=err,Mz_couple_MNm=couple,Mz_transverse_MNm=transverse,Mz_vertical_MNm=offset))
assert len(output)==156
with (p/'components.csv').open('w',encoding='utf8',newline='')as f:
    writer=csv.DictWriter(f,list(output[0]),lineterminator='\n')
    writer.writeheader();writer.writerows(output)
print(max(q['error_MH_MNm']for q in output))
print([q for q in output if q['tag']in ('U70_p11_y+00_a030','U70_p11_y+15_a030')and q['Cd']=='0.5'])
