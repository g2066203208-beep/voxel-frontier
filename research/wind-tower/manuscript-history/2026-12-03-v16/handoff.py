from pathlib import Path
import zipfile,hashlib,subprocess,re,json
w=Path('work/v16');repo='https://github.com/g2066203208-beep/voxel-frontier/blob/d9ec4b23b19b9a142b8b60bfe4c41d0ed3aec086/'
items=[('NTM_EQ01',Path('outputs/BF8_EQ01_review/BF8_EQ01_native.zip'),'research/wind-tower/novelty-review/2026-12-03/BF8-EQ01/BF8_EQ01_native.zip')]+[(f'1ETM_EQ{i}',Path(f'outputs/简化论文定稿审阅/native/BF8_ETM_EQ{i}.inp'),f'research/wind-tower/simplified-study/2026-12-03/native/BF8_ETM_EQ{i}.inp') for i in ['04','05']]
receipt=[]
for case,p,path in items:
 b=p.read_bytes();gitblob=subprocess.check_output(['git','-C','work/r57repo','rev-parse','d9ec4b2:'+path]).decode().strip();assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==gitblob
 deck=zipfile.ZipFile(p).read('BF8_EQ01.inp') if p.suffix=='.zip' else b;text=deck.decode().replace('\r','')
 duration=float(re.findall(r'^\*Dynamic[^\n]*\n\s*[^,]+,\s*([^,\n]+)',text,re.I|re.M)[-1]);receipt.append(dict(case=case,duration_s=duration,amplitudes=len(re.findall(r'^\*Amplitude,',text,re.I|re.M)),input_sha256=hashlib.sha256(deck).hexdigest(),url=repo+path))
(w/'正式算例清单.json').write_text(json.dumps(receipt,indent=2,ensure_ascii=False),encoding='utf8')
head='# 正式整塔计算与取数\n\n三组输入取自同一冻结提交，均已核对原始文件指纹及求解终点。起震时刻统一为30 s。先验收设计预压、重力平衡及模态，再解释联合响应。\n\n| 工况 | 动力步终点 / s | 幅值数 | 输入 |\n|---|---:|---:|---|\n'
head+='\n'.join(f"| {r['case']} | {r['duration_s']:.3f} | {r['amplitudes']} | [文件]({r['url']}) |" for r in receipt)
head+="""

## 取数与验收

在拥有 Abaqus 的电脑上运行 `abaqus python extract_full.py 算例.odb 同一算例.inp 输出.json`。保留原生 STA、MSG、DAT、ODB 和坐标方向定义。对照输入指纹及求解日志确认步正常结束，场帧覆盖终点本身不代表收敛质量。

- 预压和重力分别导出36根筋的末帧轴力、方向投影与合力。严禁把未结束步的末帧作为重力平衡结果。另据支座反力和外力核对整体力、力矩平衡。
- 核对设计平衡态模态频率、方向、参与质量。动力步导出参考点U1、U3、A1、A3原始历史。按实际地震施加方式核实绝对加速度，位移需扣除同期基底平动。不得仅把参考点ID作为塔顶截面定义。
- 工具对30对接缝分别报告全步与震后CAREA时程最小值、时刻，以及已保存场帧上最大正COPEN及其时刻和节点。COPEN只在场输出时刻可见。现有输入整段仅设10个场输出区间；若要报告连续过程开口峰值，提交正式作业前须在CAE增加接触输出，按输出加密对峰值、控制时刻及排序做收敛检查。
- NTM_EQ01用于输入链对照，1ETM_EQ04、1ETM_EQ05用于比较降阶候选的位移及加速度。若拟声称14个输入中的真实最大开口，需覆盖全组或提供独立漏选误差界。
"""
(w/'正式整塔计算.md').write_text(head,encoding='utf8');print(receipt)
