#!/usr/bin/env python3
"""December advisor review. Existing values only; never invokes a solver."""
from pathlib import Path
from decimal import Decimal, ROUND_HALF_UP
import csv, hashlib, json, re
MP=Path('public/thesis-studio/editor-data/manuscript-advisor-v31.json')
OUT=Path('research/wind-tower/manuscript-history/2026-12-18-advisor-full-review')
MODAL=Path('research/wind-tower/he-response-reproduction/r57-native/modal_inputs.csv')
EXPECTED='78a86b0c6b9d6a8c1d6537bc266dba268a9c22b4'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def run():
 raw=MP.read_bytes();doc=json.loads(raw);OUT.mkdir(parents=True,exist_ok=True)
 if 'december_advisor_review_20261218' in doc['online_revision']:
  assert (OUT/'verification.json').is_file()
  print('REVIEW_ALREADY_APPLIED',sha(MP));return
 blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
 assert blob==EXPECTED,('Source changed; reconcile instead of overwrite',blob)
 before=json.loads(raw);by={b['id']:b for c in doc['chapters'] for b in c['blocks']};changes=[]
 def text(bid,new):
  old=by[bid]['text'];by[bid]['text']=new
  changes.append(dict(block_id=bid,field='text',before=old,after=new))
 text('adv31-modal-p2',by['adv31-modal-p2']['text']+' 文献频率保留原表的小数写法，Abaqus参考值为0.1361 Hz。表2-9将本模型频率显示至小数点后4位，表2-10保留归档输出的5位小数；相对差异由归档数值计算，不先对频率舍入。两表的显示位数不同不代表计算精度不同。')
 rows=by['b0228']['rows'];assert rows[4][2]=='一阶整体刚度吻合较好'
 rows[4][2]='原型复现模型一阶频率相近'
 changes.append(dict(block_id='b0228',field='rows[4][2]',before='一阶整体刚度吻合较好',after=rows[4][2]))
 c2=next(c for c in doc['chapters'] if c['id']=='02')
 group=[by[i] for i in ('s2-modal-rayleigh','s2-rayleigh','s2-modal-diagnostic')]
 for b in group:c2['blocks'].remove(b)
 k=c2['blocks'].index(by['ml18-definition']);c2['blocks'][k:k]=group
 changes.append(dict(field='block_order',blocks=[b['id'] for b in group],after='adv31-modal-p2',reason='Equation 2-6 before 2-7; formulas unchanged'))
 fm={'图2-9':'图2-8','图2-10':'图2-9','图2-8':'图2-10'}
 for c in doc['chapters']:
  for b in c['blocks']:
   old=b.get('text','');new=re.sub(r'图2-(?:10|9|8)(?!\d)',lambda m:fm[m[0]],old)
   if old!=new:text(b['id'],new)
 old=by['ir17-para-25']['text'];a='以减小原控制区弯曲需求、限制全法兰峰值与附加质量为目标'
 assert old.startswith(a)
 text('ir17-para-25',old.replace(a,'以降低原控制区应力、兼顾全法兰峰值与附加质量为目标',1))
 terms={'v335-dyn-analysis':[('单独风荷载与联合的','单独风荷载与组合作用的'),('法兰联合控制帧','法兰组合作用控制帧'),('联合相对单独风荷载','组合作用相对单独风荷载')],
 'ed10-fig-5-1':[('三项联合响应','三项组合作用响应')],
 'v20-damp':[('PFAS台站记录）联合','PFAS台站记录）组合作用')],
 'v33-seismic-input':[('基准风震联合输入','基准风震组合作用输入'),('联合工况保留','组合作用工况保留')]}
 for bid,pairs in terms.items():
  new=by[bid]['text']
  for a,b in pairs:assert a in new,(bid,a);new=new.replace(a,b)
  text(bid,new)
 with MODAL.open(newline='',encoding='utf-8') as f:modal=list(csv.DictReader(f))
 t4=by['adv31-modal-tab']['rows'];t5=by['ml18-table']['rows'];checks=[]
 for i in range(4):
  v=Decimal(modal[i]['freq']);s4=str(v.quantize(Decimal('.0001'),rounding=ROUND_HALF_UP));s5=str(v.quantize(Decimal('.00001'),rounding=ROUND_HALF_UP))
  assert t4[i+1][1]==s4 and t5[i+1][1]==s5
  checks.append(dict(model='详细整塔低预压',mode=i+1,native_csv=modal[i]['freq'],table_2_9=t4[i+1][1],table_2_10=t5[i+1][1],result='rounding consistent; no decimal-place shift'))
 err1=(Decimal(modal[0]['freq'])/Decimal('0.1361')-1)*100
 err2=(Decimal('0.13718')/Decimal('0.1361')-1)*100
 assert str(err1.quantize(Decimal('.01'),rounding=ROUND_HALF_UP))==t4[1][3]=='13.18'
 assert str(err2.quantize(Decimal('.01'),rounding=ROUND_HALF_UP))=='0.79'
 he=[('8-DOF','自由衰减','0.139'),('8-DOF','运行','0.1395'),('OpenFAST','自由衰减','0.1289'),('OpenFAST','运行','0.131'),('Abaqus','自由衰减','0.1361'),('混合非线性模型','自由衰减','0.1349'),('混合非线性模型','运行','0.1213')]
 with (OUT/'modal_decimal_check.csv').open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f);w.writerow(['对象','状态或阶次','来源原值_Hz','原值小数位','当前对照显示_Hz','辨识表显示_Hz','结论'])
  for model,state,value in he:w.writerow(['何泽瑜表3-4 '+model,state,value,len(value.split('.')[1]),'0.1361' if model=='Abaqus' else '不直接列入本模型阶次对照','—','按原文保留；不同模型列不是四个阶次'])
  for c in checks:w.writerow([c['model'],c['mode'],c['native_csv'],len(c['native_csv'].split('.')[1]),c['table_2_9'],c['table_2_10'],'舍入一致，无十倍数量级错位'])
  w.writerow(['原型复现','一阶','0.13718','5','0.13718','—','本轮只复算现行值的0.79%偏差，不冒称重读该ODB'])
 assert [c['id'] for c in doc['chapters']]==[c['id'] for c in before['chapters']]
 for oc,nc in zip(before['chapters'],doc['chapters']):
  assert len(oc['blocks'])==len(nc['blocks']);newby={b['id']:b for b in nc['blocks']}
  for o in oc['blocks']:
   n=newby[o['id']]
   for key in ('equation_latex','equation_label','figure_asset','evidence_scope'):assert n.get(key)==o.get(key),(o['id'],key)
   expected=json.loads(json.dumps(o.get('rows')))
   if o['id']=='b0228':expected[4][2]='原型复现模型一阶频率相近'
   assert n.get('rows')==expected,(o['id'],'numeric tables preserved')
 eq=[int(b['equation_label'].split('-')[1]) for b in c2['blocks'] if b.get('equation_label')];assert eq==list(range(1,8))
 figs=[int(re.match(r'^图2-(\d+)',b['text'])[1]) for b in c2['blocks'] if b.get('figure_asset')];assert figs==list(range(1,11))
 qp=Path('scripts/check-issue52-evidence-repair.cjs');q=qp.read_text()
 a='if(o){for(const key of ["rows","equation_latex","equation_label","figure_asset"])assert.deepEqual(b[key],o[key],b.id+" "+key+" unchanged");}'
 b='if(o){for(const key of ["rows","equation_latex","equation_label","figure_asset"]){let expected=o[key];if(key==="rows"&&b.id==="b0228"&&manuscript.online_revision.december_advisor_review_20261218){expected=JSON.parse(JSON.stringify(expected));assert.equal(expected[4][2],"一阶整体刚度吻合较好");expected[4][2]="原型复现模型一阶频率相近";}assert.deepEqual(b[key],expected,b.id+" "+key+" unchanged except documented wording");}}'
 assert q.count(a)==1,'Unexpected legacy regression contract';qp.write_text(q.replace(a,b))
 gp=Path('research/wind-tower/governance/ADVISOR_18_REQUIREMENTS_20261215.md');g=gp.read_text();updated=[]
 for line in g.splitlines():
  if line.startswith('|04 '):
   cells=line.strip('|').split('|');assert len(cells)==7
   cells[3]+='；本轮核对何文原表与两张现行表的频率小数点/舍入及相对差异'
   cells[4]='现行图内数字与正式Word/PPT需同步；何文无完整机组3/4阶独立频率，不能硬配'
   cells[5]='前四阶组成辨识及本轮所检频率数值一致'
   line='|'+'|'.join(cells)+'|'
  elif line.startswith('|06 '):
   cells=line.strip('|').split('|');assert len(cells)==7
   cells[4]='需补代表性高风速结构响应及所选荷载传递方法的适用性说明'
   cells[5]='整机与气动力阶段已做；结构响应待补'
   cells[6]='模型方法服务研究目标；独立转轴或零警告不是导师新增前置条件'
   line='|'+'|'.join(cells)+'|'
  updated.append(line)
 gp.write_text('\n'.join(updated)+'\n\n2026-12-18逐项复核：按《老师聊天》31个查找编号核对，见 manuscript-history/2026-12-18-advisor-full-review/REVIEW.md。小数点子项本轮已核对何文表3-4、四阶归档CSV、表2-9/2-10及13.18%/0.79%计算。图内显示及正式Word/PPT同步另行处理；已完成振型辨识及改进纯震/静力对照继续沿用，不重新求解。\n',encoding='utf-8')
 doc['online_revision']['december_advisor_review_20261218']=dict(source_commit='6a308144762e1c2d184f48c79b7911361fdbdf38',before_blob=blob,scope='31-item December advisor review; exported-frequency checks and bounded presentation corrections',changes_file=str(OUT/'changes.json'),solver_invoked=False,native_result_values_modified=False)
 dump(MP,doc);dump(OUT/'changes.json',changes)
 allb=[b for c in doc['chapters'] for b in c['blocks']]
 receipt=dict(source_commit='6a308144762e1c2d184f48c79b7911361fdbdf38',before_blob=blob,before_sha256=hashlib.sha256(raw).hexdigest(),after_sha256=sha(MP),after_blob=hashlib.sha1(b'blob '+str(MP.stat().st_size).encode()+b'\0'+MP.read_bytes()).hexdigest(),native_modal_csv_sha256=sha(MODAL),native_first_four=checks,He_table_3_4_original=he,He_pdf36_printed25_sha256='85fb7d2e35a039e38e4b442deadab6ce7ddbf8bf0e57885de0238d92113f511c',He_original_page_review='Rendered and visually read in local review; workflow checks existing recorded values, not an OCR step',raw_24_page_advisor_transcript_recovered=False,decimal_scope='Original He table; four native exported rows; two current tables; two relative errors. Not all historical graphics or full ODB precision.',current_text_has_appended_reference_zero=any('0.13610' in b.get('text','') or '0.13610' in json.dumps(b.get('rows',[])) for b in allb),raw_frequency_difference_percent=str(err1),reproduction_difference_percent=str(err2),chapter2_figure_numbers=figs,chapter2_equation_numbers=eq,blocks=len(allb),figures=sum(bool(b.get('figure_asset')) for b in allb),equations=sum(bool(b.get('equation_latex')) for b in allb),changes=len(changes),solver_invoked=False,scientific_numeric_cells_changed=False)
 dump(OUT/'verification.json',receipt)
 print('DECEMBER_REVIEW_PASS',json.dumps(receipt,ensure_ascii=False))
if __name__=='__main__':run()
