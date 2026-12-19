"""V31-R52-05 research figures from existing verified numerical exports.
No Abaqus invocation, no synthetic contours, no changes to archived original files.
Run from repository root.
"""
from pathlib import Path
import hashlib,json,re
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
from matplotlib.colors import LogNorm
from matplotlib import font_manager
from PIL import Image,ImageOps,ImageDraw,ImageFont

ROOT=Path.cwd()
H=ROOT/"research/wind-tower/manuscript-history"
N=H/"2026-12-18-native-i9"
F=H/"2026-12-18-followup"
M=H/"2026-12-18-modal-loads"
R=H/"2026-12-18-thesis-revision"
OUT=ROOT/"public/thesis-studio/thesis-figures/V31-R52-05"
OUT.mkdir(parents=True,exist_ok=True)
R.mkdir(parents=True,exist_ok=True)
fonts=[f.name for f in font_manager.fontManager.ttflist]
assert "Noto Sans CJK SC" in fonts, "Install fonts-noto-cjk"
plt.rcParams.update({"font.family":"Noto Sans CJK SC","font.size":9,"axes.unicode_minus":False,"axes.linewidth":.8,"xtick.direction":"in","ytick.direction":"in","legend.frameon":False,"savefig.dpi":280,"lines.linewidth":1.0})
source={}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def use(p):
    p=Path(p);source[str(p.relative_to(ROOT))]=sha(p);return p
def csv(p):return pd.read_csv(use(p))
def js(p):return json.loads(use(p).read_text(encoding="utf8"))
def save(f,name):
    f.savefig(OUT/(name+".png"),bbox_inches="tight",pad_inches=.07,facecolor="white")
    plt.close(f)
col=["#245681","#B95634","#38806E"]
def grid(a):a.grid(axis="y",alpha=.18);a.spines[["top","right"]].set_visible(False)

# Replot published figure 2-9 from native mass-weighted values; only display precision changes.
m=csv(M/"modal_characteristics_30.csv").iloc[:4]
assert list(m["mode"])==[1,2,3,4]
assert np.allclose(m.frequency_Hz,[.15404,.15457,.52687,.57229])
fig,ax=plt.subplots(figsize=(6.4,3.0),layout="constrained")
bottom=np.zeros(4)
for k,label,c in zip(["blade_fraction_RNA_translational","hub_fraction_RNA_translational","nacelle_fraction_RNA_translational"],["叶片","轮毂","机舱"],col):
    v=100*m[k].to_numpy();ax.bar(np.arange(4),v,bottom=bottom,color=c,width=.57,label=label)
    if k.startswith("blade"):
        for i,y in enumerate(v):ax.text(i,y/2,f"{y:.2f}%",ha="center",va="center",color="white",fontsize=8)
    bottom+=v
assert np.allclose(bottom,100)
ax.set(xticks=np.arange(4),xticklabels=[f"第{i}阶\n{f:.4f} Hz" for i,f in zip(m["mode"],m.frequency_Hz)],ylabel="RNA平动质量二次型占比（%）",ylim=(0,108))
ax.legend(ncol=3,loc="upper center",bbox_to_anchor=(.5,1.15));grid(ax);save(fig,"modal_partition")
# Same constrained sixth-order fit as archived 2026-12-03 draw.py.
p=csv(H/"2026-12-03-figure-revision/modal-sections.csv")
f,axes=plt.subplots(1,2,figsize=(6.4,3.25),layout="constrained",sharey=True)
fit_errors=[]
for i,a in enumerate(axes):
    q=p[p["mode"]==i+1];h=np.r_[0,q.height_m];s=np.r_[0,q[["U1","U3"][i]].values];s=s/s[-1];x=h/h[-1]
    B=np.array([x**k for k in range(2,7)]).T
    v=np.linalg.lstsq(B[:,:4]-B[:,4,None],s-B[:,4],rcond=None)[0];v=np.r_[v,1-v.sum()]
    fit=B@v;fit_errors.append(float(np.max(np.abs(fit-s))))
    a.plot(fit,h,color=col[0],label="六次多项式");a.plot(s,h,"o",ms=2.8,mfc="white",mec=col[1],label="截面平均")
    a.set(title=f"({chr(97+i)}) {'XZ'[i]}向主分量，{q.frequency_Hz.iloc[0]:.4f} Hz",xlabel="归一化水平位移");grid(a);a.legend(fontsize=8)
axes[0].set_ylabel("高程（m）");save(f,"modal_fit")
# Native section profiles (not whole assembly or contour).
p=csv(M/"tower_mode_profiles_first4.csv")
f,axes=plt.subplots(1,4,figsize=(6.9,3.2),layout="constrained",sharey=True)
for i,a in enumerate(axes):
    q=p[p["mode"]==i+1];assert len(q)==35
    den=np.max(np.hypot(q.ux,q.uz));assert den>0
    sign=1 if q[["ux","uz"][i%2]].iloc[-1]>=0 else -1
    a.plot(np.r_[0,sign*q.ux/den],np.r_[0,q.height_m],color=col[0],label="X")
    a.plot(np.r_[0,sign*q.uz/den],np.r_[0,q.height_m],ls="--",color=col[1],label="Z")
    a.axvline(0,color=".6",lw=.5);a.set(title=f"({chr(97+i)}) 第{i+1}阶\n{m.frequency_Hz.iloc[i]:.4f} Hz",xlim=(-1.12,1.12),xticks=[-1,0,1],xlabel="归一化位移");grid(a)
axes[0].set_ylabel("高程（m）");axes[0].legend(loc="upper left",fontsize=7);save(f,"modal_profiles")

# Native time history archives, exact peaks checked against prior independent receipts.
receipt=js(N/"data/recheck.json");hist={};peak={}
for k in ["W100","W","C100","C","H22","K03","K05"]:
    q=csv(N/"data"/(k+".csv.gz"));t=q.time.to_numpy()
    assert t[0]==0 and np.all(np.diff(t)>0) and np.max(np.diff(t))<.0051
    v={"rp_U_m":np.hypot(q.U1,q.U3),"rp_Aabs_ms2":np.hypot(q.absA1,q.absA3),"base_RF_N":np.hypot(q.RF1,q.RF3),"base_RM_Nm":np.hypot(q.M1,q.M3)}
    assert np.max(abs(q.absA1-q.A1-q.agX))<1e-6 and np.max(abs(q.absA3-q.A3-q.agZ))<1e-6
    peak[k]={}
    for name,arr in v.items():
        j=int(np.argmax(arr));ref=receipt[k][name];assert abs(arr.iloc[j]/ref[0]-1)<1e-7 and abs(t[j]-ref[1])<1e-4
        peak[k][name]=[float(arr.iloc[j]),float(t[j])]
    hist[k]=(t,v)
def envelope(t,y,n=1500):
    y=np.asarray(y);w=max(1,len(y)//n);a=np.arange(0,len(y)-w+1,w);z=y[:len(a)*w].reshape(len(a),w);ix=np.unique(np.r_[0,a+z.argmin(axis=1),a+z.argmax(axis=1),len(y)-1]);return t[ix],y[ix]
metrics=[("rp_U_m","水平相对位移（m）",1),("rp_Aabs_ms2","水平绝对加速度（m/s²）",1),("base_RF_N","塔底水平合反力（MN）",1e6),("base_RM_Nm","塔底倾覆弯矩（MN·m）",1e6)]
def history_plot(ks,names,name):
    f,aa=plt.subplots(2,2,figsize=(7.1,4.6),layout="constrained")
    for i,(a,(metric,ylabel,scale)) in enumerate(zip(aa.flat,metrics)):
        for j,k in enumerate(ks):
            t,v=hist[k];x,y=envelope(t,v[metric]/scale);a.plot(x,y,label=names[j],color=col[j],ls=["-","--"][j],lw=.8)
        a.set(xlabel="时间（s）",ylabel=ylabel,title=f"({chr(97+i)})",xlim=(0,max(hist[k][0][-1] for k in ks)));a.yaxis.set_major_locator(MaxNLocator(4));grid(a)
    aa[0,0].legend(fontsize=8);save(f,name)
history_plot(["W100","H22"],["11.4 m/s NTM","22 m/s NTM"],"wind_native")
history_plot(["K03","K05"],["EQ03（K4）","EQ05（K4）"],"earthquake_native")

# Same-window saved frame maxima; peaks recomputed from six components.
frame={};frame_peaks={}
for k in ["W100","W","C100","C"]:
    q=csv(N/"data"/(k+".csv"))
    assert len(q)==111 and np.array_equal(q.t,np.arange(111))
    a,b,c,ab,ac,bc=(q[x] for x in ["S11","S22","S33","S12","S13","S23"])
    vm=np.sqrt(.5*((a-b)**2+(b-c)**2+(c-a)**2)+3*(ab**2+ac**2+bc**2))
    assert np.max(abs(vm-q.flange))<1e-8
    frame[k]=q;frame_peaks[k]=float(q.flange.max())
for a,b in [("W100","W"),("C100","C")]:assert np.all(frame[a].flange>frame[b].flange)
f,aa=plt.subplots(2,1,figsize=(6.7,4.2),layout="constrained",sharex=True,sharey=True)
for i,(a,ks) in enumerate(zip(aa,[["W100","W"],["C100","C"]])):
    for j,k in enumerate(ks):
        q=frame[k];a.plot(q.t,q.flange,color=col[j],ls=["-","--"][j],label=["原构造","IR120"][j])
        a.axhline([315,295][j],color=col[j],lw=.65,ls=":",label=["315 MPa参考值","295 MPa参考值"][j])
    a.set(title=["(a) 单独风荷载","(b) 风与地震组合作用"][i],ylabel="全法兰峰值（MPa）");grid(a)
    if i:a.axvline(30,ls=":",color=".4",lw=.7)
aa[0].legend(ncol=2,fontsize=7);aa[1].set_xlabel("风载开始后的时间（s）");save(f,"flange_time")

# Preserve original Viewer images, complete legends and original units; no colorbar alterations.
fontpath=font_manager.findfont("Noto Sans CJK SC")
font=ImageFont.truetype(fontpath,31)
def native_pair(names,labels,name,rows=1):
    pics=[Image.open(use(N/"plates"/(k+".png"))).convert("RGB") for k in names]
    cols=2;rows=(len(pics)+1)//2
    W,Hh=1080,840
    out=Image.new("RGB",(W*cols,Hh*rows),"white");dr=ImageDraw.Draw(out)
    for i,(im,label) in enumerate(zip(pics,labels)):
        # Fit whole image, do not crop original plot legend.
        im.thumbnail((W-25,Hh-75),Image.Resampling.LANCZOS)
        x=(i%cols)*W+(W-im.width)//2;y=(i//cols)*Hh+60
        out.paste(im,(x,y));dr.text(((i%cols)*W+24,(i//cols)*Hh+9),label,fill="black",font=font)
    out.save(OUT/(name+".png"))
native_pair(["W100_flange","W_flange","C100_flange","C_flange"],["(a) 原构造 单风56 s","(b) IR120 单风57 s","(c) 原构造 组合57 s","(d) IR120 组合57 s"],"flange_viewer_pair")
native_pair(["J03_DAMAGET1","J03_DAMAGET2","J05_DAMAGET1","J05_DAMAGET2"],["(a) J03 重力末态","(b) J03 选帧位移末态","(c) J05 重力末态","(d) J05 选帧位移末态"],"joint_viewer")
# Actual exported point scatter (not a generated contour).
q=csv(F/"mat/peeq_map.csv");q=q[q.step=="Gravity"]
assert len(q[q.case=="K05"])==504 and len(q[q.case=="N100"])==288 and len(q[q.case=="N120"])==288
fig,aa=plt.subplots(1,3,figsize=(7.2,3.05),layout="constrained",sharex=True,sharey=True)
norm=LogNorm(vmin=max(1e-8,float(q.PEEQ.min())),vmax=float(q.PEEQ.max()))
for i,(a,k,title) in enumerate(zip(aa,["K05","N100","N120"],["Q355·100 mm","Q420N·100 mm","Q420N·120 mm"])):
    v=q[q.case==k]
    sc=a.scatter(v.x_m,v.z_m,c=v.PEEQ,s=6,cmap="viridis",norm=norm,linewidths=0)
    a.set_aspect("equal");a.set(title=f"({chr(97+i)}) {title}\n{len(v)}个积分点",xlabel="X（m）",xlim=(-1.9,1.9),ylim=(-1.9,1.9))
    a.xaxis.set_major_locator(MaxNLocator(4));a.yaxis.set_major_locator(MaxNLocator(4))
aa[0].set_ylabel("Z（m）");fig.colorbar(sc,ax=aa,label="PEEQ（无量纲）",shrink=.75);save(fig,"anchor_peeq_points")
# Exact discrete candidate-pool optimization output, not new accelerograms.
s=csv(F/"independent-review/minimax_screen.csv");assert len(s)==9
fig,ax=plt.subplots(figsize=(6.7,2.9),layout="constrained")
x=np.arange(3);w=.24
for i,(level,label) in enumerate(zip("FDR",["多遇","设防","罕遇"])):
    v=[100*float(s[s.scenario==f"I{d}{level}"].minimax_error.iloc[0]) for d in [6,7,8]]
    ax.bar(x+(i-1)*w,v,width=w,color=col[i],label=label)
ax.axhline(20,color=".25",ls="--",lw=1,label="研究筛查阈值20%")
ax.set(xticks=x,xticklabels=["6度","7度","8度"],ylabel="最小可达最大相对谱偏差（%）",ylim=(0,72));grid(ax);ax.legend(ncol=2,fontsize=8);save(fig,"spectrum_minimax")
result={"source_files_sha256":source,"outputs_sha256":{p.name:sha(p) for p in sorted(OUT.glob("*.png"))},"histories_peak_check":peak,"frame_peaks_MPa":frame_peaks,"modal_fit_max_abs_residual":fit_errors,"scope":"Archived numerical plots and unchanged native Viewer panels; no new Abaqus calculation. Original Viewer units retained; point plot is not a full-field contour."}
(R/"figure_receipt.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
print("PASS",len(result["outputs_sha256"]),"figures,",len(source),"verified sources;",len(peak),"history peak receipts")
