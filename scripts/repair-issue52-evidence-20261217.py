#!/usr/bin/env python3
"""Repair reported-summary inconsistencies, not native solver evidence. Never runs a solver."""
from __future__ import annotations
import base64, copy, datetime, hashlib, json, math, os
from pathlib import Path
import urllib.error, urllib.parse, urllib.request

REPO = 'g2066203208-beep/voxel-frontier'
REF = '382eaa2c3368242a33648e3ea1b13435e65074ca'
PREFIX = Path('research/wind-tower/experiments/ISSUE52_RIGID_REFERENCE_20261216')
REPAIR = Path('research/wind-tower/reviews/repair-20261217')
records: list[dict] = []

def read_source(name: str, optional: bool = False) -> bytes | None:
    path = (PREFIX / name).as_posix()
    url = f'https://api.github.com/repos/{REPO}/contents/{urllib.parse.quote(path,safe="/")}?ref={REF}'
    req = urllib.request.Request(url, headers={'Authorization': 'Bearer '+os.environ['GH_TOKEN'], 'Accept':'application/vnd.github+json'})
    try:
        with urllib.request.urlopen(req, timeout=45) as response:
            obj = json.load(response)
    except urllib.error.HTTPError as exc:
        if optional and exc.code == 404:
            records.append({'path':path, 'ref':REF, 'availability':'not_found_at_pinned_path', 'http_status':404})
            return None
        raise
    raw = base64.b64decode(obj['content'])
    blob = hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
    if blob != obj['sha']:
        raise ValueError('Git blob verification failed: '+path)
    records.append({'path':path,'ref':REF,'availability':'retrieved','git_blob_sha':blob,'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)})
    return raw

def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')

summary_raw = read_source('issue52_stage1_summary.json')
sensitivity_raw = read_source('flex_sensitivity_summary.json')
manifest_raw = read_source('flex_stage1_manifest.txt')
assert summary_raw and sensitivity_raw and manifest_raw
for name, raw in [('issue52_stage1_summary.json',summary_raw),('flex_sensitivity_summary.json',sensitivity_raw),('flex_stage1_manifest.txt',manifest_raw)]:
    snapshot = REPAIR / 'source_snapshots' / REF / name
    snapshot.parent.mkdir(parents=True,exist_ok=True)
    if snapshot.exists() and snapshot.read_bytes()!=raw:
        raise ValueError('Refusing to replace immutable snapshot: '+str(snapshot))
    snapshot.write_bytes(raw)

summary = json.loads(summary_raw)
sens = json.loads(sensitivity_raw)
a, b = sens['same_ramp_comparison']['cases']
assert a['case']=='FLEX_R5_DT01' and b['case']=='FLEX_R5_DT005'
assert a['dt_max_s']==.01 and b['dt_max_s']==.005
assert a['end_theta_rad']==b['end_theta_rad'] and a['end_omega_rad_s']==b['end_omega_rad_s']

def delta(old: float,new: float) -> float:
    if not all(math.isfinite(x) for x in (old,new)) or old==0:
        raise ValueError('Invalid relative-change denominator')
    return 100*(new-old)/abs(old)

metrics = {
 'end_theta':delta(a['end_theta_rad'],b['end_theta_rad']),
 'end_omega':delta(a['end_omega_rad_s'],b['end_omega_rad_s']),
 'ctm1_absolute_peak':delta(max(abs(a['ctm1_min_Nm']),abs(a['ctm1_max_Nm'])),max(abs(b['ctm1_min_Nm']),abs(b['ctm1_max_Nm']))),
 'ctm1_positive_peak':delta(a['ctm1_max_Nm'],b['ctm1_max_Nm']),
 'ctm1_peak_to_peak':delta(a['ctm1_max_Nm']-a['ctm1_min_Nm'],b['ctm1_max_Nm']-b['ctm1_min_Nm']),
 'ctm1_end_abs':delta(abs(a['ctm1_end_Nm']),abs(b['ctm1_end_Nm'])),
 'ctm1_last5_rms':delta(a['ctm1_last5_rms_Nm'],b['ctm1_last5_rms_Nm']),
 'allke_end':delta(a['allke_end_J'],b['allke_end_J']),
 'allvd_end':delta(a['allvd_end_J'],b['allvd_end_J']),
 'allwk_end':delta(a['allwk_end_J'],b['allwk_end_J']),
}
original_percentages = copy.deepcopy(sens['same_ramp_comparison']['relative_difference_dt005_vs_dt01_percent'])
sens['same_ramp_comparison']['relative_difference_dt005_vs_dt01_percent'] = metrics
sens['same_ramp_comparison']['metric_definitions'] = {
 'signed_percent':'100*(dt005_metric-dt01_metric)/abs(dt01_metric)',
 'ctm1_absolute_peak':'max(abs(minimum),abs(maximum)) over the reported history',
 'ctm1_positive_peak':'reported maximum CTM1',
 'ctm1_peak_to_peak':'reported maximum minus reported minimum',
 'ctm1_end_abs':'absolute value of reported final CTM1',
 'ctm1_last5_rms':'reported sample RMS, not independently recomputed or time-weighted without raw history',
 'energy':'reported final values, not whole-history energy convergence',
}
sens['superseded_percentage_report'] = {'values':original_percentages,'reason':'Original percentage definitions/denominators were inconsistent with the published case values. Retained for provenance; not current results.'}
sens['repair_provenance'] = {'source_commit':REF,'repair_id':'issue52-20261217','evidence_scope':'Summary-level arithmetic correction only; no independent native ODB/history verification.'}
sens['acceptance'] = {'reported_endpoint_agreement':True,'whole_history_convergence':'not_established','local_stress_convergence':'not_established','engineering_validation':'HOLD','connector_warning':'requires effective-DOF and constraint/inertia analysis; neither automatic failure nor automatic pass'}

# Keep actual scientific input values. Do not select an unverified increment count.
bycase = {run['case']:run for run in summary['runs']}
assert set(bycase)=={'RIGID_ZERO','RIGID_ALPHA','FLEX_R05_DT005','FLEX_R5_DT01'}
old_count = bycase['FLEX_R5_DT01']['increments']
other_count = a['increments']
bycase['FLEX_R5_DT01']['reported_increment_counts'] = {'stage_summary':old_count,'same_ramp_summary':other_count}
bycase['FLEX_R5_DT01']['increments'] = None
bycase['FLEX_R5_DT01']['increment_count_status'] = 'UNRESOLVED: reconcile actual STA/ODB; 1000 and 1003 were both reported'
for c in (a,b):
    run = bycase.setdefault(c['case'],{'case':c['case'],'status':'completed_reported','duration_s':10.0,'increments':c['increments']})
    run.update({'ramp_s':5.0,'dt_max_s':c['dt_max_s'],'end_theta_rad':c['end_theta_rad'],'end_omega_rad_s':c['end_omega_rad_s'],
      'CTM1_min_MNm':c['ctm1_min_Nm']/1e6,'CTM1_max_MNm':c['ctm1_max_Nm']/1e6,'CTM1_end_MNm':c['ctm1_end_Nm']/1e6,
      'last5s_CTM1_RMS_MNm':c['ctm1_last5_rms_Nm']/1e6,'ALLKE_end_MJ':c['allke_end_J']/1e6,'ALLVD_end_MJ':c['allvd_end_J']/1e6,
      'ALLWK_end_MJ':c['allwk_end_J']/1e6,'ETOTAL_end_MJ':c['etotal_end_J']/1e6})
for name,run in bycase.items():
    run.setdefault('ramp_s',.5)
    run['verification_scope']='Reported native results; canonical summary repaired; new native traces not independently re-opened.'
summary['runs'] = list(bycase.values())
old_warning = [w for w in summary['warnings'] if 'large angle/history discrepancy' in w]
assert len(old_warning)==1
summary['superseded_warnings'] = [{'text':old_warning[0],'reason':'Compared different prescribed ramp durations. Not a same-ramp time-step comparison.'}]
summary['warnings'] = [w for w in summary['warnings'] if w not in old_warning] + [
 'The 0.5 s and 5 s ramp cases prescribe different angular histories; their 30% final-angle difference is not time-step error.',
 'Matching prescribed final rotation/velocity is a kinematic check, not independent validation of reaction torque, local deformation or full-tower dynamics.',
 'At the fixed 5 s ramp, final-energy differences are below 0.1%, but reported torque endpoint/peak measures differ more; no blanket convergence pass is issued.',
 'FLEX_R5_DT01 increment count remains unresolved until actual STA/ODB is supplied; no guess is substituted.',
 'Raw summary/history file references at the pinned source commit require recovery or upload; manifest hashes alone do not establish file accessibility.',
]
summary['repair_provenance']={'source_commit':REF,'source_summary_sha256':hashlib.sha256(summary_raw).hexdigest(),'source_sensitivity_sha256':hashlib.sha256(sensitivity_raw).hexdigest(),'repair_id':'issue52-20261217','raw_data_modified':False,'solver_invoked':False}
summary['same_ramp_sensitivity_file']='flex_sensitivity_summary.json'
summary['approval']='ISOLATED_REPORTED_DIAGNOSTICS_ONLY_FULL_TOWER_HOLD'

raw_summary = read_source('FLEX_R5_DT005_summary.json',optional=True)
raw_history = read_source('FLEX_R5_DT005_history_raw.csv',optional=True)
# Never synthesize missing files under their original evidence names.
for name,raw in [('FLEX_R5_DT005_summary.json',raw_summary),('FLEX_R5_DT005_history_raw.csv',raw_history)]:
    if raw is not None:
        (REPAIR/'source_snapshots'/REF/name).write_bytes(raw)
summary['raw_evidence_availability']='missing_at_reported_pinned_paths' if raw_summary is None or raw_history is None else 'retrieved_requires_independent_review'
write_json(PREFIX/'issue52_stage1_summary.json',summary)
write_json(PREFIX/'flex_sensitivity_summary.json',sens)
(PREFIX/'flex_stage1_manifest.txt').write_bytes(manifest_raw)
write_json(REPAIR/'source_receipts.json',records)
write_json(REPAIR/'numerical_corrections.json',{'baseline':'dt_max=.01 s; ramp=5 s','comparison':'dt_max=.005 s; ramp=5 s','percentages':metrics,'source_metrics_preserved':True,'raw_data_independently_read':False})
write_json(REPAIR/'validation.json',{'summary_runs':len(summary['runs']),'fifth_case_in_runs':True,'stale_dt_warning_removed':True,'increment_disagreement_explicit':True,'native_data_written':False,'source_bytes_preserved':True,'solver_invoked':False})
assert len(summary['runs'])==5 and summary['runs'][-1]['case']=='FLEX_R5_DT005'
assert math.isclose(metrics['ctm1_absolute_peak'],1.2551556772153944,rel_tol=1e-12)
assert math.isclose(metrics['ctm1_end_abs'],-7.169803802799015,rel_tol=1e-12)
assert abs(metrics['allke_end'])<.1 and abs(metrics['allwk_end'])<.1
assert summary['runs'][3]['increments'] is None
print('SUMMARY_REPAIR_PASS',json.dumps(metrics,ensure_ascii=False))
print('EVIDENCE_STATUS',summary['raw_evidence_availability'])
