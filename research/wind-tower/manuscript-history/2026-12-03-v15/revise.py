from pathlib import Path
import json,subprocess,shutil
w=Path('work/v15');o=Path('outputs/学位论文修订V15');o.mkdir(exist_ok=True);prev=Path('outputs/学位论文修订V14');shutil.copytree(prev/'figures',o/'figures',dirs_exist_ok=True)
raw=lambda f:subprocess.check_output(['git','-C','work/r57repo','show','f569e0e:public/thesis-studio/editor-data/'+f])
d=json.loads(raw('manuscript-v8-bem.json'));(o/'owner-published-draft.json').write_bytes(raw('owner-published-draft.json'));r=json.loads((w/'result.json').read_bytes());c=next(c for c in d['chapters'] if c['id']=='06');i=next(i for i,b in enumerate(c['blocks']) if b['id']=='v14-anc')
c['blocks'].insert(i+1,dict(id='v15-flange',kind='paragraph',text=f"设计模型的36处顶锚位于半径{r['anchor_radius_max']:.3f} m的圆周上，混凝土顶面内缘半径为{r['inner']:.3f} m，二者相隔{r['inner']-r['anchor_radius_max']:.3f} m。在预压步时间{r['frame']:.6f}的保存帧，法兰底面靠近锚固圆的两圈节点（半径1.735和1.765 m）的平均竖向位移为−7.967 mm；对应混凝土内缘和外缘的节点环分别为−6.849和−6.374 mm。三个节点区的差异反映法兰截面沿半径的差动位移。第31节塔段按四层实体单元统计，由下至上各层96个积分点中拉伸损伤变量为正者依次为0、0、96和48个。损伤集中于靠近法兰的上半段；这一空间分布描述已收敛帧，尚不能归因于单一构件或约束。"))
d['online_revision']['version']='V15';(o/'manuscript-v8-bem.json').write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf8')
