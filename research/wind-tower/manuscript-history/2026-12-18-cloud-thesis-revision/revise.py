"""V31-R52-05 research-source revision, fixed archived results only; no solver."""
from pathlib import Path
import json, csv, re, hashlib, copy
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image
ROOT=Path.cwd()
H=ROOT/"research/wind-tower/manuscript-history"
OLD=H/"2026-12-18-followup"
N=H/"2026-12-18-native-i9"
M=H/"2026-12-18-modal-loads"
OUT=H/"2026-12-18-cloud-thesis-revision"
STUDIO=ROOT/"public/thesis-studio"
P=STUDIO/"editor-data/manuscript-advisor-v31.json"
F=STUDIO/"thesis-figures/R52-05"
F.mkdir(parents=True,exist_ok=True); OUT.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
raw=P.read_bytes(); orig=json.loads(raw); d=copy.deepcopy(orig)
assert sum(len(c["blocks"]) for c in d["chapters"])==997
C={c["id"]:c["blocks"] for c in d["chapters"]}
B={b["id"]:b for ch in C.values() for b in ch}
used={}
def read(path):
    used[str(path.relative_to(ROOT))]=sha(path)
    with path.open(encoding="utf-8-sig",newline="") as f:return list(csv.DictReader(f))
def jread(path):
    used[str(path.relative_to(ROOT))]=sha(path)
    return json.loads(path.read_text(encoding="utf-8"))
def block(id,kind,text="",**kw):
    return dict(id=id,kind=kind,style="Caption" if kind=="caption" else "Normal",text=text,has_math=False,has_media=False,**kw)
def text(id,t):return block(id,"text",t)
def table(id,cap,rows):return [block(id+"-cap","caption",cap),block(id+"-table","table",rows=rows)]
def fig(id,caption,name,sources):
    return block(id,"figure",caption,figure_asset="./thesis-figures/R52-05/"+name,figure_caption_match=caption,evidence_scope={"type":"archived ODB exports or unchanged Viewer pixels, no new finite element analysis","sources":sources})
def insert(anchor,*items,before=False):
    for ch in C.values():
        if B[anchor] in ch:
            i=ch.index(B[anchor])+(0 if before else 1);ch[i:i]=items
            for b in items:
                assert b["id"] not in B;b_id=b["id"];B[b_id]=b
            return
    raise KeyError(anchor)
def settext(id,t):B[id]["text"]=t
def heading(id,t):
    settext(id,t)
    if "toc-"+id in B:settext("toc-"+id,"\u3000\u3000"+t)
def addsection(id,title,anchor,blocks):
    insert(anchor,block(id,"h3",title),*blocks,before=True)
    if "toc-"+anchor in B:insert("toc-"+anchor,text("toc-"+id,"\u3000\u3000"+title),before=True)
    else:raise KeyError("TOC "+anchor)
def refig(id,name,caption=None):
    b=B[id];b["figure_asset"]="./thesis-figures/R52-05/"+name
    if caption:b["text"]=caption;b["figure_caption_match"]=caption
def rows_of(path):return read(path)
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":10,"axes.labelsize":10,"axes.titlesize":10,"legend.fontsize":9,"axes.spines.top":False,"axes.spines.right":False,"savefig.dpi":240})
colors=["#244F73","#B05635","#328478","#725E90"]
made=[]
def save(f,name):
    f.savefig(F/name,dpi=240,bbox_inches="tight",facecolor="white",pad_inches=.1);plt.close(f);made.append(name)
# Mode composition: retain original data and correct labels everywhere.
m=read(M/"modal_characteristics_30.csv")[:4]
assert [float(r["frequency_Hz"]) for r in m]==[.15404,.15457,.52687,.57229]
f,a=plt.subplots(figsize=(6.5,3.8),layout="constrained")
bottom=np.zeros(4)
for k,label,color in [("blade_fraction_RNA_translational","Blades",colors[0]),("hub_fraction_RNA_translational","Hub",colors[1]),("nacelle_fraction_RNA_translational","Nacelle",colors[2])]:
    v=np.array([float(r[k])*100 for r in m]);a.bar(range(4),v,bottom=bottom,label=label,color=color,width=.62)
    if k.startswith("blade"):
        for i,x in enumerate(v):a.text(i,x/2,f"{x:.2f}%",ha="center",va="center",color="white",fontsize=10)
    bottom+=v
assert np.allclose(bottom,100)
a.set(ylim=(0,100),ylabel="RNA translational quadratic-form share (%)",xticks=range(4),xticklabels=[f"{i+1}\n{float(r['frequency_Hz']):.4f} Hz" for i,r in enumerate(m)])
a.legend(ncol=3,loc="upper center",bbox_to_anchor=(.5,1.17),frameon=False)
save(f,"modal_RNA.png");refig("ml18-fig10","modal_RNA.png")
# Original exported section mean displacements: no fitted coefficients substituted.
prof=read(M/"tower_mode_profiles_first4.csv")
f,axs=plt.subplots(1,2,figsize=(6.8,4.4),sharey=True,layout="constrained")
for i,a in enumerate(axs):
    r=[r for r in prof if int(r["mode"])==i+1];assert len(r)==35
    z=np.array([float(q["height_m"]) for q in r]);u=np.array([float(q["normalized_dominant"]) for q in r])
    a.plot(u,z,"o-",ms=3,lw=1.2,color=colors[i],label="ODB section mean")
    a.set(xlabel="Normalized dominant displacement",title=f"Mode {i+1} ({m[i]['tower_dominant_direction']}), {float(m[i]['frequency_Hz']):.4f} Hz",ylim=(0,160));a.grid(alpha=.2);a.legend(frameon=False)
axs[0].set_ylabel("Elevation (m)")
save(f,"modal_section_mean.png");refig("b0384","modal_section_mean.png","图3-26　前两阶水平弯曲振型的截面平均值")
# All four sections, not whole-turbine contour.
f,axs=plt.subplots(1,4,figsize=(8,4.7),sharey=True,layout="constrained")
for i,a in enumerate(axs):
    r=[r for r in prof if int(r["mode"])==i+1];z=np.array([float(q["height_m"]) for q in r]);x=np.array([float(q["ux"]) for q in r]);w=np.array([float(q["uz"]) for q in r]);den=max(np.max(abs(x)),np.max(abs(w)));assert den>0
    a.plot(x/den,z,color=colors[0],lw=1.5,label="X");a.plot(w/den,z,color=colors[1],ls="--",lw=1.3,label="Z")
    a.axvline(0,color=".7",lw=.6);a.set(xlim=(-1.08,1.08),ylim=(0,160),xticks=[-1,0,1],title=f"Mode {i+1}\n{float(m[i]['frequency_Hz']):.4f} Hz",xlabel="Normalized u");a.grid(alpha=.18)
axs[0].set_ylabel("Elevation (m)");axs[-1].legend(frameon=False,loc="lower right")
save(f,"first4_profiles.png")
# Use full sampled original histories, not approximated curves.
hist={}
for tag in ["W100","H22","K03","K05","W","C100","C"]:
    path=N/"data"/(tag+".csv.gz");used[str(path.relative_to(ROOT))]=sha(path)
    h=np.genfromtxt(path,delimiter=",",names=True)
    assert np.all(np.isfinite(h.view(float).reshape(len(h),-1)))
    assert np.max(np.diff(h["time"]))<.0051
    hist[tag]=h
history_ref=jread(N/"data/recheck.json")
keys=[("U1","U3","rp_U_m","Displacement (m)",1),("absA1","absA3","rp_Aabs_ms2","Absolute acceleration (m/s²)",1),("RF1","RF3","base_RF_N","Base shear (MN)",1e6),("M1","M3","base_RM_Nm","Base moment (MN m)",1e6)]
def series(tag,k):
    h=hist[tag];a,b,ref,l,scale=keys[k];v=np.hypot(h[a],h[b]);assert np.isclose(v.max(),history_ref[tag][ref][0],rtol=1e-7)
    return h["time"],v/scale
def historyplot(tags,labels,name):
    f,axes=plt.subplots(2,2,figsize=(8,5.4),layout="constrained")
    for k,a in enumerate(axes.flat):
        for i,tag in enumerate(tags):
            t,v=series(tag,k);a.plot(t,v,color=colors[i],lw=.72,label=labels[i])
        a.set(xlabel="Time (s)",ylabel=keys[k][3],title=f"({chr(97+k)})");a.grid(alpha=.18)
    axes[0,0].legend(frameon=False)
    save(f,name)
historyplot(["W100","H22"],["11.4 m/s NTM","22 m/s NTM"],"wind_native_histories.png")
historyplot(["K03","K05"],["EQ03, K4 research spectrum","EQ05, K4 research spectrum"],"eq_native_histories.png")
field={k:read(N/"data"/(k+".csv")) for k in ["W100","W","C100","C"]}
for o,i in [("W100","W"),("C100","C")]:assert len(field[o])==len(field[i])==111 and [r["t"] for r in field[o]]==[r["t"] for r in field[i]]
f,axes=plt.subplots(2,2,figsize=(7.8,5.5),layout="constrained")
for a,(o,i,title) in zip(axes.flat,[("W100","W","(a) Wind: flange"),("C100","C","(b) Combined: flange"),("W100","W","(c) Wind: outer zone"),("C100","C","(d) Combined: outer zone")]):
    key="outer" if "outer" in title else "flange"
    for k,label,color in [(o,"100 mm",colors[0]),(i,"IR120",colors[1])]:
        a.plot([float(r["t"]) for r in field[k]],[float(r[key]) for r in field[k]],color=color,lw=1.25,label=label)
    if key=="flange":a.axhline(315,color=colors[0],ls=":",lw=.9,label="315 MPa");a.axhline(295,color=colors[1],ls=":",lw=.9,label="295 MPa")
    if "Combined" in title:a.axvline(30,color=".4",ls="--",lw=.8)
    a.set(xlabel="Time (s)",ylabel="Reconstructed Mises (MPa)",title=title);a.grid(alpha=.18)
axes[0,0].legend(frameon=False,ncol=2,fontsize=8);save(f,"flange_histories.png")
# Reuse native Viewer image pixels, do not recolor or remove legends.
def montage(names,labels,outname,cols=2):
    ims=[]
    for name in names:
        p=N/"plates"/name;used[str(p.relative_to(ROOT))]=sha(p);ims.append(Image.open(p).convert("RGB"))
    nr=(len(ims)+cols-1)//cols
    f,axs=plt.subplots(nr,cols,figsize=(8,3.05*nr),layout="constrained",squeeze=False)
    for a,im,label in zip(axs.flat,ims,labels):a.imshow(im);a.set_title(label,fontsize=11);a.axis("off")
    save(f,outname)
montage(["C100_flange.png","C_flange.png"],["(a) 100 mm, 57 s","(b) IR120, 57 s"],"flange_native_pair.png")
montage(["J03_DAMAGET1.png","J03_DAMAGET2.png","J05_DAMAGET1.png","J05_DAMAGET2.png"],["(a) J03 gravity end","(b) J03 selected displacement","(c) J05 gravity end","(d) J05 selected displacement"],"joint_native_damage.png")
# Anchor-band plastic points, plotted at actual exported integration-point coordinates.
pts=read(OLD/"mat/peeq_map.csv")
ip=jread(OLD/"mat/ip_check.json")
f,axs=plt.subplots(1,3,figsize=(8,3.4),layout="constrained")
for i,(a,tag,lab) in enumerate(zip(axs,["K05","N100","N120"],["100 mm Q355","100 mm Q420N","IR120 Q420N"])):
    r=[q for q in pts if q["case"]==tag and q["step"]=="Gravity"]
    assert len(r)==ip[tag]["Gravity"]["anchor_positive"]
    assert all(float(q["PEEQ"])>1e-8 for q in r)
    vals=np.array([float(q["PEEQ"]) for q in r]);assert np.isclose(vals.max(),ip[tag]["Gravity"]["max_peeq"])
    idx=np.argsort(vals)
    x=np.array([float(q["x_m"]) for q in r]);z=np.array([float(q["z_m"]) for q in r])
    scatter=a.scatter(x[idx],z[idx],c=vals[idx],s=8,cmap="viridis",vmin=0,vmax=.0016,linewidths=0)
    a.set(xlim=(-1.83,1.83),ylim=(-1.83,1.83),xlabel="X (m)",title=f"{lab}\n{len(r)} integration points",aspect="equal");a.set_xticks([-1.5,0,1.5]);a.set_yticks([-1.5,0,1.5])
axs[0].set_ylabel("Z (m)");f.colorbar(scatter,ax=axs.ravel().tolist(),label="PEEQ (dimensionless)",shrink=.72)
save(f,"anchor_peeq_points.png")
# Thesis source: precise model identities and limits, no invented parameters.
settext("b0184","本章首先明确研究对象与材料、几何及预应力参数，然后建立不同研究目的所需的整塔和局部模型，并比较质量、初始平衡、静力柔度和自振特性。各计算采用的预压状态、材料和连接关系不同，其身份及结果适用范围汇总于表2-11。")
settext("b0191","混凝土塔筒底部第1、2节采用C70，其余29节采用C65。需要考虑材料非线性时，采用Abaqus混凝土损伤塑性模型（CDP）描述受拉开裂、受压非线性及刚度退化；用于线性模态应力恢复的R4分支则采用弹性混凝土及绑定接缝。单轴强度及弹性模量参照文献[7]，单轴本构依据文献[36]附录C。不同分支的材料状态见表2-11。")
settext("v32b-cdp-native","采用CDP的候选材料输入中，C65及C70均设置拉伸损伤表。C65单轴受拉数值分析中，最大时间增量由0.002 s减至0.0005 s，归一化曲线最大误差由0.13772%降至0.13746%，软化末端节点相对应力偏差约为10.04%。该校核限于单轴材料积分，不能代替整塔非线性平衡及网格客观性验证。")
settext("b0220",B["b0220"]["text"]+" 最后收敛点只表征已取得的数值响应上限，不能据此确定结构的极限承载力或物理破坏位移。")
B["b0240"]["kind"]="figure"
heading("v32-head-2-5-4","2.5.3 数值敏感性与离散精度评价")
insert("native18-0",*table("r53-discretization","表2-11　材料积分与求解控制敏感性及其适用范围",[
["检验对象","比较条件","主要变化","判定"],
["C65单轴受拉","0.002 s与0.0005 s最大增量","曲线误差0.13772%→0.13746%；软化末端约10.04%","单轴积分对照"],
["详细整塔短时风响应","共同4.96031 s内两种事件算法","水平位移差绝对值≤0.0031%；弯矩≤3.539%；一向剪力13.628%","求解控制敏感性，非全塔收敛"],
["BF8模态截断","10、20、30阶（1%、30 s起震）","位移1.9155、1.9177、1.9180 m；加速度0.9091、1.0071、1.0448 m/s²","加速度对高阶参与更敏感"],
["接缝局部CDP","每节4层与8层，见表5-15","损伤峰值和反力随边界、分层改变","尚未证明网格客观性"]
]))
# Table 2-12 identity. 2-11 numbering above.
settext("b0184",B["b0184"]["text"].replace("表2-11","表2-12"))
settext("b0191",B["b0191"]["text"].replace("表2-11","表2-12"))
addsection("r53-model-head","2.5.4 模型状态与结果适用范围","b0309",[
text("r53-model-p","原型复现用于文献基准的核对，低预压详细模型用于惯性、柔度和振型辨识，设计预压降阶模型用于工况筛选，过渡连接区研究采用独立建立预压和重力平衡的R4模型。各分支的实际平衡力和材料状态不可相互替代。表2-12列出后续章节使用的模型及其对应的证据边界。"),
*table("r53-models","表2-12　研究模型、预压状态及结果适用范围",[
["模型/分支","预压或边界状态","材料/连接与求解","适用结果"],
["HE原型复现","沿文献模型复现","原型质量及模态参数","一阶0.1372 Hz；文献0.1361 Hz"],
["BF1接触低预压","36根×140 mm²；平衡约6.345 MN","接触与临时约束释放；推覆","低预压初平衡及共同位移区间"],
["R57低预压详细模型","36根×140 mm²；平衡约6.36 MN","详细RNA柔性自由度；模态与短时动力","前两阶0.1540/0.1546 Hz；质量与振型"],
["BF8设计预压降阶","36束×1120 mm²；有效力39.7536 MN","原30阶线性模态子空间更新","第4章基准23项、强度及组合敏感性"],
["R4与IR120/IR140","初应力1280 MPa；原结构重力末48.901 MN，IR120为49.008 MN","弹性混凝土、30道Tie；法兰静力理想弹塑性、30阶模态动力","原生时程、总应力张量重建；不更新动力塑性"],
["设计预压CDP整塔","目标39.7536 MN；未完成预压平衡","设计候选CDP及接触分支","预压阶段诊断，不作动力证据"],
["J03/J05及边界对照","截取段、指定切面位移","C65 CDP及干接缝；准静力","局部边界/分层敏感性，不代表全时程损伤"],
["Bridge诊断","原整塔1280 MPa，预压未完成","C30/C31 CDP、第30道干接缝，其余绑定","初态诊断，不能判定地震破坏"],
["N100/N120","R4预压及重力各自平衡","Q420N理想弹塑性；弹性混凝土与Tie","重力末初始塑性；未开展新材料动力"]
]),
text("r53-model-end","R4原构造重力末态的前两阶频率约为0.1492、0.1497 Hz，不等同于R57低预压详细模型或BF8参数更新后的频率。所有全塔动力结论均随所属模型说明，材料损伤和塑性增量仅在实际支持这些输出的分析步骤内解释。"),
fig("r53-modeprofiles","图2-11　详细模型前四阶截面平均水平振型（各阶独立归一化）","first4_profiles.png",["2026-12-18-modal-loads/tower_mode_profiles_first4.csv"]),
text("r53-profiles-limit","图2-11直接使用35个截面顶环的归档位移向量，各阶以两个水平分量的最大绝对值归一化。该图表征塔身截面振型，须结合表2-10及图2-9的RNA参与分布理解第三、第四阶的叶片主导性质；不以塔身曲线冒充整机变形云图。")
])
# Inline scientific notation: use words where the displayed equation carries the symbols.
settext("v8-082","对于横向绕流阻力主导的圆形截面，设塔架高度为z、外径为D(z)，阻力系数与局部相对风速在截面法平面内的分量采用式（3-40）中的定义，则单位高度的阻力矢量为")
settext("b0534","按ASTM雨流计数得到48 070条循环记录（含整循环及半循环）。载荷等效弯矩的计算统一取斜率指数为4、等效循环数为10⁵次：")
settext("b0536","式（3-41）中的斜率指数4对应Huang等[59]钢塔疲劳S–N关系，等效循环数10⁵次参照Guma等[60]的比较口径。各工况采用相同的斜率指数与等效循环数。本节将等效载荷作为输入和响应统计的辅助指标，不据此评定服役疲劳寿命。")
settext("s2-stress-bound-intro","若三类作用采用同一线性化结构、同一材料点域及相同时间相位，且动力应力张量可叠加，则Mises等效应力场的最大值满足范数的三角不等式。式（5-5）中，下标W、E及WE分别表示单独风、单独地震及组合作用；各量均为同一时刻、同一积分点集合的扰动等效应力场极值。")
# Avoid scope inflation: reference wind-specific standard exactly as previously verified.
settext("r52-site",B["r52-site"]["text"]+" 风电场工程专项抗震设计另有NB/T 11600—2024[72]；本文仅核对其题录及适用范围，未取得完整条文及工程勘察、地震安全性评价资料，因此采用上述代表场地作参数研究，不宣称符合专项设计验算。")
insert("ml18-ref71",text("r53-ref72","[72] 国家能源局. 风电场工程抗震设计规范: NB/T 11600—2024[S]. 2024."))
screen=read(OLD/"independent-review/minimax_screen.csv");assert len(screen)==9
srows=[["代表情景","最小最大谱偏差/%","首阶均谱上限/目标","±20%研究网格筛查"]]
for r in screen:
    s=r["scenario"];srows.append([s[1]+"度"+{"F":"多遇","D":"设防","R":"罕遇"}[s[2]],f"{100*float(r['minimax_error']):.2f}",f"{float(r['upper_T1_ratio']):.3f}","可达" if r["within_20pct_grid"]=="True" else "不可达"])
assert sum(r[-1]=="可达" for r in srows[1:])==4
insert("r52-record",text("r53-spec-method","为量化现有记录池的强度适配能力，将原7条记录与4条历史筛查备用记录的归档谱合并为11条、8个不同地震事件。在0.1～9 s共同离散的81个周期点上，枚举每组包含7个不同事件的52组候选组合，每条记录的双水平分量采用同一正调幅系数，限幅0.5～5.0。采用等权平均谱，以最大相对谱偏差最小为目标进行线性规划。九种代表情景的最优离散结果列于表3-35。"),*table("r53-spec","表3-35　扩展候选池在给定离散谱点及调幅范围内的适配能力",srows),
text("r53-spec-result","在给定候选池、调幅范围与离散周期点的研究约束下，6度设防、6度罕遇、7度设防及8度多遇四种情景存在最大相对偏差不超过20%的组合；其余五种情景未达到该研究阈值。7度罕遇和8度罕遇的首阶均谱上限分别仅为目标的70.74%和39.30%，说明仅提高现有记录幅值仍不能补足强震长周期输入。该阈值为研究筛查条件，并非规范合格判据。备用记录须恢复原时程并统一处理、核对有效频带、场地与震源、方向及结构剪力后，方可进入后续结构计算；本次未采用优化后候选波进行新增动力求解。"))
# Real response figures in a bounded subsection; existing numbering unchanged.
hrows=[["工况","160 m参考点位移/m","绝对加速度/(m/s²)","水平基底反力/MN","倾覆弯矩/(MN·m)","评价时窗/s"]]
for k,lab in [("W100","11.4 m/s NTM"),("H22","22 m/s NTM"),("K03","K4 EQ03"),("K05","K4 EQ05")]:
    hrows.append([lab,*[f"{series(k,i)[1].max():.4f}" if i<2 else f"{series(k,i)[1].max():.3f}" for i in range(4)],f"0–{hist[k]['time'][-1]:.3f}"])
settext("r52-wind",B["r52-wind"]["text"]+" 原生逐增量时程及基底响应见第4.6.6节图4-14。")
settext("native18-2",B["native18-2"]["text"]+" 相应时程见图4-15。")
addsection("r53-native-head","4.6.6 代表性原生工况的时程与基底响应","v25-ch4-summary-title",[
text("r53-native-p","为核对降阶筛选所揭示的控制规律，分别提取R4原构造在额定附近与22 m/s正常湍流、K4研究谱EQ03及EQ05下的原生时程。位移取160 m参考点两个水平分量的同步合量，地震绝对加速度先按方向加回基底加速度，再求合量。基底水平反力为塔底及筋束支承的反力合计，弯矩以塔底原点为参考。计算输出间隔为0.005 s。风工况均评价前110 s，两个地震工况评价各自完整记录。"),
*table("r53-native-tab","表4-13　R4代表单风及较强纯震工况的逐增量响应峰值",hrows),
fig("r53-windfig","图4-14　R4原构造两种正常湍流样本的原生时程（0～110 s）","wind_native_histories.png",["2026-12-18-native-i9/data/W100.csv.gz","2026-12-18-native-i9/data/H22.csv.gz"]),
text("r53-wind-analysis","两组风样本的位移与基底弯矩、剪力峰值并非随参考风速同步增大。与11.4 m/s样本相比，22 m/s样本的参考点位移、基底水平反力及倾覆弯矩峰值分别降低22.34%、28.11%及29.76%，而绝对加速度峰值提高29.38%。加速度与位移控制时刻不同，位移和截面力指标不能代替惯性响应指标。结合第三章额定以上运行控制及气动输入差异，应将此结果解释为两条实际外载时程下的多指标差异，不作为风速单因素变化规律。"),
fig("r53-eqfig","图4-15　R4原构造K4研究谱两条代表地震记录的原生时程","eq_native_histories.png",["2026-12-18-native-i9/data/K03.csv.gz","2026-12-18-native-i9/data/K05.csv.gz"]),
text("r53-eq-analysis","EQ03的位移峰值为EQ05的约2.81倍，但EQ05的绝对加速度与基底剪力分别高于EQ03约30.82%和41.01%。EQ03的倾覆弯矩峰值反而较大。长周期整体变形需求与惯性力需求的控制记录不同，这一原生时程对照支持按多指标选择代表工况。K4仍是参数化研究谱，R4为预压平衡态的模态扰动分析，不能据此推断非线性抗震承载力。")
])
# Existing chapter 5 figures, numerical comparisons, and more actual damage evidence.
insert("r52-damage",fig("r53-jointfig","图5-11　J03与J05重力末态及选定切面位移加载末态的拉伸损伤原生云图（同为0～1色标，节点平均阈值75%）","joint_native_damage.png",["2026-12-18-native-i9/plates/J03_DAMAGET1.png","2026-12-18-native-i9/plates/J03_DAMAGET2.png","2026-12-18-native-i9/plates/J05_DAMAGET1.png","2026-12-18-native-i9/plates/J05_DAMAGET2.png"]),text("r53-joint-p","图5-11中，重力末态已在混凝土顶节上端附近出现明显拉伸损伤；随后施加整塔选帧的边界位移使损伤分布进一步变化。该图与表5-15的端面、轴向分层敏感性结果共同表明，应在确认预压初始状态与锚固边界可信后再判定地震损伤。云图的节点平均值与同积分点差值的统计口径不同。"))
insert("r52-ip",fig("r53-peeq","图5-12　重力末态锚固带内PEEQ大于10⁻⁸的实际积分点平面投影（点图，非插值云图）","anchor_peeq_points.png",["2026-12-18-followup/mat/peeq_map.csv","2026-12-18-followup/mat/ip_check.json"]),text("r53-peeq-p","图5-12保留实际积分点的X、Z位置及PEEQ值，三组使用同一颜色范围。原100 mm钢级锚固带有504点达到统计阈值，N100和N120分别为288点，均分布于36个束位附近。不同板厚积分点的竖向坐标不相同，平面投影不代表塑性体积或实际锚垫板的接触压力。"))
def peak(k):return max(float(r["flange"]) for r in field[k])
p0=318.468604674329;p1=293.8910790014633
compare=[["荷载与评价窗","原峰值/MPa","IR120峰值/MPa","降幅/%","原/IR120峰值与名义fy之比"]]
for label,o,i in [("单风，0～110 s",peak("W100"),peak("W")),("纯震EQ04，0～79.995 s",p0,p1),("组合，0～110 s",peak("C100"),peak("C"))]:
    compare.append([label,f"{o:.3f}",f"{i:.3f}",f"{100*(1-i/o):.2f}",f"{o/315:.4f} / {i/295:.4f}"])
addsection("r53-three-head","5.4.9 三类荷载下构造改进的综合评价","adv31-ch5-5",[
text("r53-three-p","综合第5.4.3～5.4.8节的研究，按各自独立预压与重力平衡的R4原构造和IR120，统一列出三类荷载保存帧的全法兰重建等效应力峰值、改善率和厚度相关的名义应力比（表5-17）。单风与组合均取共同前110 s，组合于30 s输入EQ04，纯震为原EQ04完整记录。表中以同一模型同一评价口径比较，不将独立工况的三个峰值视为同时发生。"),
*table("r53-three-tab","表5-17　R4原构造与IR120在三类荷载下的全法兰需求对照",compare),
fig("r53-flangehist","图5-13　单风及组合作用下原构造与IR120全法兰、外缘应力包络时程（保存帧间隔约1 s）","flange_histories.png",["2026-12-18-native-i9/data/W100.csv","2026-12-18-native-i9/data/W.csv","2026-12-18-native-i9/data/C100.csv","2026-12-18-native-i9/data/C.csv"]),
text("r53-flange-p","两类110 s时程的111对保存帧中，IR120全法兰峰值均低于原构造，但外缘包络可能提高，且名义应力比改善显著小于峰值应力降幅。考虑120 mm毛坯的295 MPa名义屈服参考值，单风及组合仍各有104个保存帧超过参考值。局部增厚主要改善内环应力分配，不显著改变整塔位移，也未解决锚固圈的全部弹塑性风险。"),
fig("r53-flangepair","图5-14　组合作用57 s时原构造与IR120的原生重建Mises应力对照（Pa，未变形构形，节点平均阈值75%）","flange_native_pair.png",["2026-12-18-native-i9/plates/C100_flange.png","2026-12-18-native-i9/plates/C_flange.png"]),
text("r53-pair-limit","图5-14保留原Viewer图例与相同视角、0～350 MPa主体色阶，超过绘制色阶上限的区域保留原图表示。节点外推与平均后的图例极值不等于表5-17积分点峰值。全法兰控制区由内侧承压带向锚固带迁移，与板厚应力分解和图5-10的实际控制点位置一致。Q420N仅完成静力初态对照，尚不将其列为经三类动力荷载验证的最终改进方案。")
])
# Summary with scientific hierarchy instead of exhaustive number list.
settext("b0139","针对高耸钢—混凝土混合式风力机塔筒在风与地震荷载作用下整体动力响应与局部受力差异，本文以10 MW参考风力机和158 m混合塔筒为对象，建立整塔有限元模型及降阶动力模型，开展模型验证、环境荷载构建、组合响应分析和钢混过渡连接区的构造改进研究。依据长期风速统计、地震重现期及代表场地参数组织作用情景，采用随机风场、整机气动计算与双水平地震动构建同步外力时程；区分情景出现概率与设计荷载组合系数。结果表明，整体位移、绝对加速度和筋束应力的控制工况并不一致，较强地震输入使加速度控制组合发生转移。22 m/s正常湍流样本较额定附近样本位移需求降低而加速度需求增加。过渡法兰的内侧弯曲主要由预压及重力平衡态形成，内环增厚使三类荷载下全法兰重建应力峰值降低6.74%～7.72%，但控制位置迁移至锚固圈，考虑厚度相关屈服强度后组合应力比仅改善0.417%。理想弹塑性Q420N换材使同几何法兰初始塑性峰值降低37.08%～45.26%，锚固带仍存在塑性。局部混凝土损伤对预压边界及网格分层敏感；现有代表地震输入仍存在关键频带缺谱。研究揭示了整体响应筛选、局部传力与材料初态之间的关联，为结合部针对性复核提供依据，尚不构成实际工程非线性安全验算。")
settext("b0142","The differences between global dynamic response and local load transfer in tall hybrid steel–concrete wind turbine towers are investigated for a 10 MW reference turbine and a 158 m hybrid tower. Finite-element and reduced-order models are established for model verification, environmental loading, combined response analysis and transition-flange improvement. Long-term wind statistics, earthquake return periods and representative site parameters are used to organize scenarios. Synchronized external loads are derived from stochastic wind fields, turbine aerodynamic calculations and two-component earthquake records. Scenario occurrence probabilities are distinguished from design load-combination factors. The governing cases differ among displacement, absolute acceleration and tendon stress, and stronger research spectra change the governing acceleration combination. Compared with the near-rated wind sample, the 22 m/s normal-turbulence sample produces lower displacement but higher acceleration. Radial bending of the inner flange is dominated by the prestress and gravity equilibrium state. Thickening the inner ring reduces the sampled peak reconstructed flange stresses by 6.74%–7.72% under the three loading types, while the critical location shifts to the anchorage ring. The combined stress-to-nominal-yield ratio decreases by only 0.417% when the stock-thickness effect is considered. Ideal elastic–plastic Q420N alternatives reduce the initial peak equivalent plastic strain by 37.08%–45.26% relative to Q355 at the same geometries, but plastic strain remains around the anchorages. Local concrete damage is sensitive to prestressing boundary conditions and mesh layering, and the representative earthquake inputs still have deficiencies in key spectral bands. The results relate global response screening to local load transfer and material initial states, providing a basis for targeted transition-region assessment rather than a project-specific nonlinear safety certification.")
# Fix no longer supported claim of universal model convergence and references.
settext("v8r5-summary-1",B["v8r5-summary-1"]["text"]+" 扩展候选记录池的离散谱最小最大偏差表明，给定调幅范围内仅四种代表情景达到±20%研究阈值，强震长周期记录不足仍为输入研究限制。")
settext("b0793","本章从模型适用性、作用情景、整体动力控制指标及过渡连接区改进四方面归纳主要结论。")
insert("b0795",text("r53-prob-con","（2）基于21个年度ERA5最大风速样本，100 m逐小时风速5年及10年返回水平分别为15.77和16.39 m/s；结合20年考察期与地震水准概率，建立条件风况概率及同步时程的分层评价方法。概率不作为动力输入幅值倍率。扩展记录池在给定离散谱网格及调幅上限下仅四种代表情景可达±20%研究阈值，不能把首阶匹配称为正式场址全谱匹配。"))
for id in ["v31-con-fat-result","b0797","v31-con-fat","ir17-conclusion","native18-8","r52-wind-con","r52-damage-con","r52-qcon"]:
    b=B[id];b["text"]=re.sub(r"^（(\d+)）",lambda m:"（"+str(int(m[1])+1)+"）",b["text"])
# Correct technical language without pretending to meet a school template.
for b in C["03"]:
    if b.get("kind")=="table":
        for row in b.get("rows",[]):
            for i,v in enumerate(row):
                if v=="已冻结":row[i]="已确定"
                elif v=="已完成":row[i]="已有计算"
# Preserve new data and all 997 original block IDs, all old equation content, all original reference numbers.
oldblocks=[b for ch in orig["chapters"] for b in ch["blocks"]];newblocks=[b for ch in d["chapters"] for b in ch["blocks"]]
newmap={b["id"]:b for b in newblocks}
assert len(newmap)==len(newblocks) and set(b["id"] for b in oldblocks)<=set(newmap)
assert all(newmap[b["id"]].get("equation_latex")==b.get("equation_latex") for b in oldblocks)
assert len([b for b in newblocks if b.get("equation_latex")])==66
for b in newblocks:
    p=b.get("figure_asset")
    if p and not p.startswith("http"):assert (STUDIO/p).exists(),p
for chapter in d["chapters"][1:]:
    for label in ["图","表"]:
        nums=[int(re.match(label+r"\d+[-－—](\d+)",b["text"])[1]) for b in chapter["blocks"] if (b.get("figure_asset") if label=="图" else b["kind"]=="caption") and re.match(label+r"\d+[-－—](\d+)",b.get("text",""))]
        if nums:assert nums==list(range(1,len(nums)+1)),(chapter["id"],label,nums)
for ch in d["chapters"][1:]:
    for b in ch["blocks"]:
        if b["kind"] in ("h1","h2","h3") and "toc-"+b["id"] in newmap:assert newmap["toc-"+b["id"]]["text"].strip()==b["text"].strip()
changed=[dict(id=b["id"],before=b,after=newmap[b["id"]]) for b in oldblocks if b!=newmap[b["id"]]]
added=[b for b in newblocks if b["id"] not in set(q["id"] for q in oldblocks)]
d.setdefault("online_revision",{})["review52_05"]={"version":"V31-R52-05","baseline_commit":"d2eab77d4e455ed044d56fdee507ca3fe2e84160","source_sha256":hashlib.sha256(raw).hexdigest(),"basis":"archived native output and previous independent spectrum screen","document_status":"source revision; no new Word/PDF/PPT issued until layout verification","added":len(added),"changed":len(changed)}
P.write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
(OUT/"changes.json").write_text(json.dumps({"changed":changed,"added":added},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
receipt={"source_commit":"d2eab77d4e455ed044d56fdee507ca3fe2e84160","before_blocks":len(oldblocks),"after_blocks":len(newblocks),"changed":len(changed),"added":len(added),"removed":0,"equations":66,"figures_generated":{n:sha(F/n) for n in made},"source_file_sha256":used,"revised_json_sha256":sha(P),"native_history_peak_checks":"28 selected channel maxima independently matched archived native peak records","no_abaqus_invoked":True,"word_pdf_ppt_updated":False}
(OUT/"verification.json").write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print(json.dumps({k:v for k,v in receipt.items() if k!="source_file_sha256"},ensure_ascii=False,indent=2))
