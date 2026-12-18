"""python plot.py REPOSITORY PATH_TO_native [OUT], requires audit.py, Matplotlib and a CJK font."""
from audit import geo, report, dest, math
import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Polygon
from matplotlib.collections import LineCollection
from matplotlib import font_manager
font=next(f for f in ("Microsoft YaHei","Noto Sans CJK SC","Source Han Sans SC","SimHei")
          if f in {x.name for x in font_manager.fontManager.ttflist})
mpl.rcParams.update({"font.family":font,"font.size":12.5,"axes.unicode_minus":False,"text.color":"#162C40",
                     "axes.labelcolor":"#233B50","ytick.color":"#395268","xtick.color":"#395268"})
teal, red, blue, gray = "#057966","#B32D24","#185591","#536D80"
def peak_xy(case):
    d=report["cases"][case]["flange_peak"]
    return d["X_m"],d["Z_m"]
a,b=peak_xy("C100"),peak_xy("C")
print("X,Z,angle from X to Z:",[(x,z,math.degrees(math.atan2(z,x))%360) for x,z in (a,b)])
n,e,w,origin=geo[120]
centers={i:tuple(sum(c*n[k][j] for k,c in wt.items()) for j in (0,2)) for i,wt in w.items()}
cx,cz=centers[4]
r=math.hypot(cx,cz)
def local(x,z):
    return ((-cz*(x-cx)+cx*(z-cz))*1000/r,(cx*(x-cx)+cz*(z-cz))*1000/r)
def uv(k):
    x,y,z=n[k]
    return local(x,z)
fig=plt.figure(figsize=(12.4,7.2))
ax=fig.add_axes([.025,.19,.453,.73])
bx=fig.add_axes([.572,.19,.40,.73])
for p in (ax,bx):p.set_aspect("equal")
fig.text(.25,.94,"(a)  组合 57 s  ·  全法兰 X–Z 投影",ha="center",fontsize=16,weight="bold")
fig.text(.766,.94,"(b)  IR120  ·  第 4 束锚固区放大",ha="center",fontsize=16,weight="bold")
ax.set_xlim(-2.77,2.77)
ax.set_ylim(-2.7,2.7)
ax.axis("off")
for radius,c,edge in ((2.485,"#EDF1F4",gray),(1.80,"#B6E1D8","none"),(1.7,"#EDF1F4","none"),(1.60,"white",gray)):
    ax.add_patch(Circle((0,0),radius,facecolor=c,edgecolor=edge,lw=1.1))
ax.scatter(*zip(*centers.values()),s=18,c=teal,zorder=3)
ax.scatter(*a,s=115,color=blue,marker="D",edgecolor="white",zorder=6)
ax.scatter(*b,s=160,color=red,marker="*",edgecolor="white",lw=.5,zorder=6)
for pt,xy,label,c in ((a,(-.16,.77),"100 mm   6114 / IP5\nr = 2.121 m",blue),
                      (b,(.0,-.79),"IR120   4992 / IP8\nr = 1.728 m",red)):
    ax.annotate(label,pt,xy,ha="center",va="center",fontsize=13,weight="bold",color=c,
        arrowprops=dict(arrowstyle="-",color=c,lw=1.4,shrinkB=6))
ax.text(0,0,"36 束   ·   r = 1.750 m",ha="center",va="center",color=teal,fontsize=13)
ax.add_patch(Circle((cx,cz),.132,facecolor="none",edgecolor=red,lw=1.5,zorder=5))
ax.annotate("第 4 束",(.41,-1.84),(1.36,-2.41),fontsize=12.5,color=red,ha="center",va="center",
            arrowprops=dict(arrowstyle="-",color=red,lw=1.1),bbox=dict(fc="white",ec="none",pad=1))
for xy,label,ofs in [((-1.95,-2.42),"X",(.13,0)),((-2.58,-1.79),"Z",(0,.13))]:
    ax.annotate("",xy,(-2.58,-2.42),arrowprops=dict(arrowstyle="->",lw=1.3,color=gray))
    ax.text(xy[0]+ofs[0],xy[1]+ofs[1],label,ha="center",va="center",fontsize=12)
bx.set_xlim(-46,46)
bx.set_ylim(-53,43)
bx.set_xlabel("切向偏移 / mm",labelpad=5)
bx.set_ylabel("径向偏移 / mm（向外为正）",labelpad=7)
bx.tick_params(labelsize=11)
for sp in bx.spines.values():sp.set_color("#A2B5C2")
lines=[]
for idx,el in e.items():
    if max(n[k][1] for k in el)<.11999:continue
    points=[uv(k) for k in el[4:]]
    if min(math.hypot(*p) for p in points)<110:
        lines.append(points+[points[0]])
bx.add_collection(LineCollection(lines,colors="#B8CAD4",linewidths=.65))
bx.add_patch(Polygon([uv(k) for k in e[4992][4:]],facecolor="#FFDDD6",edgecolor=red,lw=1.5,zorder=2))
for k,v in w[4].items():
    x,y=uv(k)
    bx.plot([x,0],[y,0],ls="--",lw=1.1,color=teal,zorder=3)
    bx.scatter(x,y,s=75,c=teal,edgecolor="white",lw=.6,zorder=4)
    bx.annotate(f"{k}  ·  {100*v:.2f}%",(x,y),(22*(1 if x>0 else -1),29 if y>0 else -6),
                ha="center",va="center",color=teal,fontsize=12.5,
                bbox=dict(fc="white",ec="none",pad=1.4),arrowprops=dict(arrowstyle="-",lw=.95,color=teal,shrinkB=4))
bx.scatter(0,0,marker="+",s=110,lw=2.4,c="#102D42",zorder=5)
bx.text(0,7,"第 4 束中心",ha="center",va="center",fontsize=11.5,bbox=dict(fc="white",ec="none",pad=1))
bx.scatter(*local(*b),s=155,c=red,marker="*",zorder=6)
bx.annotate("IP8",local(*b),(-27,-25),ha="center",fontsize=13,color=red,weight="bold",
            bbox=dict(fc="white",ec="none",pad=1),arrowprops=dict(arrowstyle="-",lw=1.2,color=red))
bx.annotate("4992 单元\n上表面投影",(-7,-38),(17,-38),ha="center",va="center",color=red,
            bbox=dict(fc="white",ec="none",pad=2),arrowprops=dict(arrowstyle="-",lw=1.2,color=red))
fig.text(.5,.026,"菱形和星形分别标记两方案的峰值积分点。绿色圆点在左图表示束位，在右图表示方程分配节点及其权重。",ha="center",fontsize=12,color=gray)
fig.savefig(dest/"anchor_map.png",dpi=225,facecolor="white")
plt.close(fig)
