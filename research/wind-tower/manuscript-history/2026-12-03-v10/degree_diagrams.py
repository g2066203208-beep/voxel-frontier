exec(open('work/degree_plates.py',encoding='utf-8-sig').read())
def scheme(name,items,labels):
 fig,ax=plt.subplots(figsize=(8.1,2.6));ax.axis('off');ax.set(xlim=(0,1),ylim=(0,1))
 for x,txt in zip([.155,.5,.845],items):
  ax.text(x,.53,txt,ha='center',va='center',fontsize=10.5,linespacing=1.7,bbox=dict(boxstyle='round,pad=.7',facecolor='#eff6f7',edgecolor='#346976'))
 for x,lab in zip([.327,.672],labels):
  ax.annotate('',xy=(x+.05,.53),xytext=(x-.05,.53),arrowprops=dict(arrowstyle='->',color='#274956'));ax.text(x,.72,lab,ha='center',fontsize=9)
 save(fig,name)
scheme('mode-fit',['塔架特征向量\n截面节点平移','沿高截面平均\n按塔顶位移归一化','弯曲振型多项式\n前后向、侧向各两阶'],['提取','拟合'])
scheme('rna-check',['组件质量与惯量\n质心位置、惯量积','统一塔顶参考点\n坐标旋转与平行轴变换','六组单位荷载\n平动与转动加速度'],['组装','比对'])
scheme('interface',['上部机组\n叶片、轮毂与机舱','塔顶参考点\n三向力与三向力矩','混合塔架\n塔身位移与接缝需求'],['荷载变换','施加'])

