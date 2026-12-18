import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as t
plt.rcParams.update({"font.family":"Microsoft YaHei","axes.unicode_minus":False})
fig,ax=plt.subplots(figsize=(7.4,2.8))
v=[.1361,.13718]
ax.set_ylim(-.6,1.6)
ax.set_xlim(.134,.140)
ax.set_yticks([1,0],['文献[9]有限元模型','原型复现模型'])
ax.set_xticks([.134,.135,.136,.137,.138,.139,.140])
ax.xaxis.set_major_formatter(t.FormatStrFormatter('%.4f'))
ax.grid(axis='x',color='#dbe3e7',lw=.7)
for j,f in enumerate(v):
 ax.plot([f],[1-j],'o',color=['#315c75','#137c77'][j],ms=9)
 ax.annotate(f'{f:.4f} Hz',(f,1-j),xytext=(9,0),textcoords='offset points',va='center',fontsize=11)
ax.set_xlabel('一阶水平弯曲频率 / Hz',labelpad=7)
ax.set_title('按未舍入频率计算的相对偏差为 0.79%',fontsize=11,pad=6)
for a in ('top','left','right'):ax.spines[a].set_visible(False)
ax.tick_params(axis='y',length=0,pad=8)
fig.tight_layout()
fig.savefig('V31-R52-Frequency.png',dpi=220)
