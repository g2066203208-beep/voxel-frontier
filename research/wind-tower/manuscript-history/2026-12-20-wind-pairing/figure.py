"""Paired EQ04 screening plot. Run after screen.py, no plotting packages needed."""
import csv
from pathlib import Path

folder = Path(__file__).resolve().parent
with (folder / "shifts.csv").open(encoding="utf8", newline="") as stream:
    pts = {(r['metric'], r['window'], float(r['onset_s']), float(r['reference_speed_mps'])):
           float(r['combined_peak']) for r in csv.DictReader(stream)}
s = ['<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="660" viewBox="0 0 1100 660">',
     '<title>同一 EQ04 地震记录下两条正常湍流风样本的组合响应差</title>',
     '<rect width="1100" height="660" fill="white"/>',
     '<g font-family="Microsoft YaHei, Noto Sans CJK SC, Arial, sans-serif" fill="#172f42">']


def label(x,y,t,size=17,side="start",weight=400):
    s.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{side}" font-weight="{weight}">{t}</text>')


def line(x,y,a,b,color="#d9e1e6",width=1,dash="none"):
    s.append(f'<line x1="{x:.2f}" y1="{y:.2f}" x2="{a:.2f}" y2="{b:.2f}" stroke="{color}" stroke-width="{width}" stroke-dasharray="{dash}"/>')


label(45,44,"同一地震记录下，哪条风时程的组合峰值更大？",26,"start",700)
label(45,79,"原构造 R4  ·  正常湍流  ·  EQ04  ·  线性时程重建     纵坐标为 22 m/s 样本峰值减去 11.4 m/s 样本峰值",17)
for x, color, name, dash in [(55,"#215d92","各自地震时段","none"),(305,"#c25a18","共同风时段 30.000～94.995 s","7 5")]:
    line(x,116,x+41,116,color,3,dash)
    label(x+51,122,name,17)
label(1050,122,"正值表示 22 m/s 样本较大",16,"end")
for k,title,top,lo,hi,grid in [
        ("U_m","(a)  160 m 参考点水平位移峰值之差 / m",169,-.6,0,[-.6,-.4,-.2,0]),
        ("Aabs_ms2","(b)  160 m 参考点水平绝对加速度峰值之差 / (m/s²)",387,-.15,.25,[-.1,0,.1,.2])]:
    def X(t):
        return 117+(t-15)*61.2
    def Y(v):
        return top+20+145*(hi-v)/(hi-lo)
    label(47,top,title,18,"start",600)
    for j in grid:
        line(X(15),Y(j),X(30),Y(j),"#708497" if j == 0 else "#d8e0e7",1.7 if j == 0 else 1)
        label(X(15)-16,Y(j)+6,f"{j:.1f}",16,"end")
    for j in [15,17.5,20,22.5,25,27.5,30]:
        line(X(j),Y(hi),X(j),Y(lo),"#e1e7eb")
        if k=="Aabs_ms2":
            label(X(j),Y(lo)+25,str(j),16,"middle")
    for win,color,dash in [("event","#215d92","none"),("common","#c25a18","7 5")]:
        d=[]
        for i in range(31):
            t=15+i/2
            gap=pts[k,win,t,22.]-pts[k,win,t,11.4]
            d.append(f"{X(t):.1f},{Y(gap):.1f}")
            if win=="event":
                s.append(f'<circle cx="{X(t):.2f}" cy="{Y(gap):.2f}" r="3.4" fill="{color}"/>')
        s.append(f'<polyline points="{" ".join(d)}" stroke="{color}" stroke-width="2.3" fill="none" stroke-dasharray="{dash}"/>')
label(575,607,"起震时刻 / s",18,"middle")
label(45,641,"每 0.5 s 平移同一记录。各点共用两条风样本，不能视为独立试验。两条曲线相近处有重叠。",16)
s.append('</g></svg>')
(folder / 'rank.svg').write_bytes(('\n'.join(s)+'\n').encode('utf8'))
