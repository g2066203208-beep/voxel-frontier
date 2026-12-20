"""BF8 fixed linear model: replay two archived winds, then evaluate new 150-channel inputs.

No Abaqus, OpenFAST or TurbSim process is started. See README for units and limits.
"""
import os
for var in ('OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ[var] = '1'

import argparse
import csv
import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path

import numpy as np
import scipy
from scipy.linalg import eigh, expm
from scipy.signal import lfilter

DT, XI, START = .005, .01, 6000
EQ_LENGTH = dict(zip(('EQ%02d' % k for k in range(1, 8)),
                     (40000, 20600, 37864, 16000, 17000, 36000, 49800)))
KEYS = ('U_m', 'A_ms2', 'tendon_delta_MPa')
ARCHIVE = '506359994e97fa3615a6e7d6883396d136fc3076f6a68314f6be4f9c2051a6a6'
ROM = {
    'cases.csv': 'e52556bd62f8f65791a88c963005d7c812e33305b2c55cf8de55cfbe6c2f3bdf',
    'inputs/participation.txt': '5d37d5e33b673da108c923e5ce95264e6d3e4c72910bbfb815b3f1c2d9560913',
    'inputs/simple_modes.npz': '28606531f7d696a1f1f48c19211c3f882746565ce1de49b23f0fbd3343d96873',
    'inputs/section_modes.npz': '575cb76aa2056db417721bb6932afb899d52a2428881836db8098ee1fc6bb84b',
}


def check(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    with path.open('rb') as fp:
        return hashlib.file_digest(fp, 'sha256').hexdigest()


def table(path, rows):
    check(rows, str(path))
    with path.open('w', encoding='utf8', newline='') as fp:
        w = csv.DictWriter(fp, fieldnames=rows[0].keys(), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def get_amplitudes(pack, item):
    raw = pack.read('K4_CAP5/R57_K4_CAP5_' + item['case'] + '.inp')
    check(hashlib.sha256(raw).hexdigest() == item['new_inp_sha256'], item['case'])
    a = {}
    for m in re.finditer(rb'^\*Amplitude, name=([^,\r\n]+)[^\n]*\n([^*]+)', raw, re.I | re.M):
        data = b','.join(x.strip().rstrip(b',') for x in m[2].strip().splitlines())
        v = np.fromstring(data, sep=',').reshape(-1, 2)
        key = m[1].decode()
        check(key not in a and np.isfinite(v).all() and (np.diff(v[:, 0]) > 0).all(), key)
        a[key] = v
    return a


def earthquake(pack, item):
    # Restore the original BF8 baseline intensity, NOT the unscaled raw record.
    a = get_amplitudes(pack, item)
    ratio = item['ratio_from_original_deck']
    check(ratio > 0 and abs(ratio * item['original_scale'] - item['candidate_raw_scale']) < 1e-10,
          'archive amplitude ratio')
    vals = []
    for k in ('EQ_X_EAST_SI', 'EQ_Z_MINUS_NORTH_SI'):
        t, v = a[k].T
        check(len(t) == EQ_LENGTH[item['case']] and np.max(abs(t - np.arange(len(t))*DT)) < 1e-9, k)
        vals.append(v / ratio)
    return np.column_stack(vals)


def wind_data(names, t, values, channels):
    channels = [str(x) for x in np.asarray(channels).astype(str)]
    check(len(channels) == 150 and set(channels) == set(names), 'wind amplitude names')
    check(t.shape in ((12000,), (12001,)) and np.max(abs(t - np.arange(len(t))*.05)) < 1e-8,
          'wind time must use local seconds at 0.05 s steps from 0')
    if values.shape == (len(t), 150):
        values = values.T
    check(values.shape == (150, len(t)) and np.isfinite(values).all(), 'wind table')
    return values[[channels.index(k) for k in names], :12000].astype(np.float64, copy=False)


def archived_wind(pack, item, names):
    a = get_amplitudes(pack, item)
    t = a[names[0]][:, 0]
    check(len(a) == 152 and len(t) == 12000 and
          all(np.array_equal(t, a[k][:, 0]) for k in names), 'archive wind')
    # Two EQ channels in the combined archive are deliberately excluded.
    return wind_data(names, t, np.stack([a[k][:, 1] for k in names]), names)


def external_wind(path, names):
    with np.load(path, allow_pickle=False) as z:
        speed = float(z['speed_mps'].item())
        turb = str(z['turbulence'].astype(str).item())
        if turb == 'ETM':
            turb = '1ETM'
        check(np.isfinite(speed) and speed > 0 and turb in ('NTM', '1ETM'), 'wind identifiers')
        data = wind_data(names, z['time_s'], z['values'], z['names'])
    return (speed, turb), data


class BF8:
    def __init__(self, root):
        # The projected matrices follow simplified-study/2026-12-03/run.py.
        with np.load(root / 'simple_modes.npz') as m, np.load(root / 'section_modes.npz') as z:
            self.names, self.coeff = list(m['names']), m['coeff']
            B = z['modal_chords']
            line = z['ends'][:, 1] - z['ends'][:, 0]
            length = np.linalg.norm(line, axis=1)
            u = line / length[:, None]
            ax = np.einsum('msd,sd->ms', B, u)
            P = B - ax[:, :, None]*u
            da = .00112 - .00014
            dp = 39.75355895461417e6/36 - z['base_S11']*.00014
            check(np.array_equal(z['labels'], np.arange(1, 37)), 'tendon labels')
            check(np.allclose(z['frequencies'], m['freq']), 'original frequencies')
            K = np.diag((2*np.pi*m['freq'])**2) + (ax*(195e9*da/length)) @ ax.T
            K += np.einsum('isd,jsd,s->ij', P, P, dp/length)
            M = np.eye(30) + np.einsum('isd,jsd,s->ij', B, B, 7850*da*length/3)
            lam, V = eigh(K, M)
            check(lam.min() > 0 and np.allclose(V.T @ M @ V, np.eye(30)), 'BF8 eigenvectors')
            self.w, self.V = np.sqrt(lam), V
            dg = np.einsum('isd,s->id', B, 7850*da*length/2)
            self.gamma = V.T @ (np.loadtxt(root / 'participation.txt')[:, [0, 2]] + dg[:, [0, 2]])
            self.shape = V.T @ m['top'][:, [0, 2]].astype(float)
            self.strand = V.T @ ax / length * 195000

    def wind_force(self, data):
        coarse = self.coeff @ data
        t = np.arange(119991)*DT
        raw = np.arange(12000)*.05
        return self.V.T @ np.stack([np.interp(t, raw, f) for f in coarse])

    @staticmethod
    def oscillator(p, w):
        # Exact first-order hold on each interval. q and v start at zero.
        A = np.array([[0, 1, 0, 0], [-w*w, -2*XI*w, 1, 0],
                      [0, 0, 0, 1], [0, 0, 0, 0]])
        S = expm(DT*A)
        T = S[:2, :2]
        b1 = S[:2, 3]/DT
        d = p[1:, None]*b1 + p[:-1, None]*(S[:2, 2] - b1)
        x = np.zeros((len(p), 2))
        for j in range(2):
            k = 1-j
            y = d[:, j].copy()
            y[1:] += T[j, k]*d[:-1, k] - T[k, k]*d[:-1, j]
            x[1:, j] = lfilter([1], [1, -np.trace(T), np.linalg.det(T)], y)
        return x.T

    @staticmethod
    def pole_solution(p, w):
        # Independent first-order complex pole recurrence for simultaneous forcing.
        r = w*complex(-XI, np.sqrt(1-XI**2))
        c = np.expm1(r*DT)
        b1 = (c-r*DT)/(r*r*DT)
        u = np.zeros(len(p), dtype=complex)
        u[1:] = (c/r-b1)*p[:-1] + b1*p[1:]
        z = lfilter([1.], [1., -np.exp(r*DT)], u)
        q = z.imag / r.imag
        return q, z.real + r.real*q

    def solve(self, f, ag=None, independent=False):
        # Columns: signed relative top displacement, absolute top acceleration,
        # and 36 signed tendon stress increments (MPa).
        n = f.shape[1]
        q, acc = np.empty((n, 30)), np.empty((n, 30))
        method = self.pole_solution if independent else self.oscillator
        for j, w in enumerate(self.w):
            x, v = method(f[j], w)
            q[:, j] = x
            acc[:, j] = f[j] - w*w*x - 2*XI*w*v
        y = np.column_stack((q @ self.shape, acc @ self.shape, q @ self.strand))
        if ag is not None:
            y[:, 2:4] += ag
        check(np.isfinite(y).all(), 'nonfinite response')
        return y



def peaks(y):
    u = np.hypot(y[:, 0], y[:, 1])
    a = np.hypot(y[:, 2], y[:, 3])
    k, strand = np.unravel_index(y[:, 4:].argmax(), y[:, 4:].shape)
    i, j = int(u.argmax()), int(a.argmax())
    return (float(u[i]), float(a[j]), float(y[k, 4+strand])), (i, j, int(k)), int(strand)+1


def replay(refs, records, wind, eq, y):
    r = refs[wind, eq]
    v = peaks(y)[0]
    check(int(r['npts']) == len(y)+int(float(r['window_start_s'])/DT), 'baseline length')
    row = dict(wind=wind, eq=eq, samples=len(y), start_s=r['window_start_s'])
    for key, val in zip(KEYS, v):
        ref = float(r[key])
        err = abs(val/ref-1)
        check(err < 1e-7, 'baseline mismatch '+str((wind, eq, key, err)))
        row[key] = val
        row['reference_'+key] = ref
        row['rel_error_'+key] = err
    records.append(row)


def summarize_case(info, x, y, z):
    result = dict(info)
    w = peaks(x)[0]
    e = peaks(y)[0]
    c, times, strand = peaks(z)
    data = []
    for j, key in enumerate(KEYS):
        result['wind_'+key], result['eq_'+key], result[key] = w[j], e[j], c[j]
        result[key+'_time_s'] = (START+times[j])/200
        result[key+'_change_pct'] = 100*(c[j]/w[j]-1)
        cols = [2*j, 2*j+1] if j < 2 else [strand+3]
        k = times[j]
        for axis, col in zip(['X', 'Z'] if j < 2 else ['PT%02d' % strand], cols):
            data.append(dict(**info, metric=key, axis_or_tendon=axis, time_s=(START+k)/200,
                             wind_at_peak=float(x[k, col]), quake_at_peak=float(y[k, col]),
                             sum_at_peak=float(z[k, col])))
    result['tendon_1based'] = strand
    return result, data


def wind_group(rows):
    groups = {}
    for r in rows:
        groups.setdefault((r['window'], r['speed_mps'], r['turbulence']), []).append(r)
    grouped = []
    for (win, speed, turb), members in sorted(groups.items()):
        check({r['eq'] for r in members} == set(EQ_LENGTH), 'missing record')
        for key in KEYS:
            r = max(members, key=lambda m: m[key])
            ratios = [m[key+'_change_pct'] for m in members]
            grouped.append(dict(window=win, speed_mps=speed, turbulence=turb, metric=key,
                                records=len(members), controlling_eq=r['eq'], envelope=r[key],
                                time_s=r[key+'_time_s'], wind_same_window=r['wind_'+key],
                                eq_same_window=r['eq_'+key], change_pct=r[key+'_change_pct'],
                                minimum_change_pct=min(ratios), maximum_change_pct=max(ratios),
                                count_above_wind=sum(q > 0 for q in ratios)))
    return grouped


def record_group(rows):
    groups = {}
    for r in rows:
        for t in ('both', r['turbulence']):
            groups.setdefault((r['window'], r['eq'], t), []).append(r)
    grouped = []
    for (win, eq, t), members in sorted(groups.items()):
        for key in KEYS:
            r = max(members, key=lambda m: m[key])
            grouped.append(dict(window=win, eq=eq, turbulence_group=t, metric=key,
                                wind_samples=len(members), controlling_speed_mps=r['speed_mps'],
                                controlling_turbulence=r['turbulence'], envelope=r[key],
                                time_s=r[key+'_time_s']))
    return grouped


def save_history(folder, key, array, receipts):
    if folder:
        path = folder / (key+'.npy')
        np.save(path, array, allow_pickle=False)
        receipts[path.name] = dict(shape=list(array.shape), sha256=sha(path))


def run(args):
    out = args.out.resolve()
    check(out != args.rom.resolve(), 'use a different output directory')
    out.mkdir(parents=True, exist_ok=True)
    if args.signed_dir:
        args.signed_dir.mkdir(parents=True, exist_ok=True)
    check(sha(args.archive) == ARCHIVE, 'seismic source archive checksum')
    for rel, expected in ROM.items():
        check(sha(args.rom / rel) == expected, rel)
    with (args.rom/'cases.csv').open(encoding='utf-8-sig') as fp:
        refs = {(r['wind'], r['eq']): r for r in csv.DictReader(fp)
                if r['branch']=='BF8' and r['modes']=='30'}
    check(len(refs) == 23, 'expected 23 baseline rows')
    model = BF8(args.rom/'inputs')
    checks = dict(model='BF8', modal_damping=XI, frequencies_Hz=list(model.w/(2*np.pi)),
                  onset_s=START*DT, dt_s=DT, archive_sha256=ARCHIVE, rom_sha256=ROM,
                  python=sys.version.split()[0], numpy=np.__version__, scipy=scipy.__version__,
                  source_script_sha256=sha(Path(__file__)), wind_inputs=[], seismic_inputs=[],
                  signed_histories={}, new_abaqus_runs=0, new_openfast_runs=0, new_turbsim_runs=0)
    quake, ag, check_rows, direct = {}, {}, [], []
    wind_results, rows, components = [], [], []
    seen = set()
    wind_hashes = set()
    histories = checks['signed_histories']
    with zipfile.ZipFile(args.archive) as pack:
        source = {r['case']: r for r in json.loads(pack.read('receipt.json'))['records']
                  if r['scenario'] == 'K4_CAP5'}
        for eq in EQ_LENGTH:
            a = ag[eq] = earthquake(pack, source[eq])
            y = quake[eq] = model.solve(-model.gamma @ a.T, a)
            replay(refs, check_rows, '-', eq, y)
            checks['seismic_inputs'].append(dict(eq=eq, samples=len(a),
                deck_sha256=source[eq]['new_inp_sha256'],
                divide_deck_by=source[eq]['ratio_from_original_deck'],
                original_scale=source[eq]['original_scale']))
            save_history(args.signed_dir, eq, y, histories)
            save_history(args.signed_dir, eq+'_ground', a, histories)

        def inputs():
            for t in ('NTM', '1ETM'):
                item = source[t+'_EQ04']
                yield (11.4, t), archived_wind(pack, item, model.names), item['case'], item['new_inp_sha256']
            # No new wind is evaluated until all archived controls pass.
            check(len(check_rows) == 23, 'baseline incomplete')
            for path in sorted(args.wind, key=lambda p: p.name):
                wind, values = external_wind(path, model.names)
                yield wind, values, path.name, sha(path)

        for (speed, turb), data, name, digest in inputs():
            check((speed, turb) not in seen, 'repeated wind label')
            seen.add((speed, turb))
            data_hash = hashlib.sha256(np.ascontiguousarray(data, dtype='<f8').tobytes()).hexdigest()
            check(data_hash not in wind_hashes, 'duplicate 150-channel load set')
            wind_hashes.add(data_hash)
            checks['wind_inputs'].append(dict(speed_mps=speed, turbulence=turb, source=name,
                source_sha256=digest, canonical_150x12000_f64_sha256=data_hash))
            fw = model.wind_force(data)
            w = model.solve(fw)
            check(len(w) == 119991, 'wind length')
            if speed == 11.4:
                replay(refs, check_rows, turb, '-', w)
            save_history(args.signed_dir, 'W_'+str(speed)+'_'+turb, w, histories)
            v, ti, st = peaks(w)
            wind_results.append(dict(speed_mps=speed, turbulence=turb, full_duration_s=599.95,
                U_m=v[0], U_time_s=ti[0]/200, A_ms2=v[1], A_time_s=ti[1]/200,
                tendon_delta_MPa=v[2], tendon_time_s=ti[2]/200, tendon_1based=st))
            for eq, y in quake.items():
                x = w[START:START+len(y)]
                z = x+y
                if speed == 11.4:
                    replay(refs, check_rows, turb, eq, z)
                for win, n in (('event', len(y)), ('common', min(EQ_LENGTH.values()))):
                    info = dict(window=win, speed_mps=speed, turbulence=turb, eq=eq,
                                samples=n, start_s=30., end_s=(START+n-1)/200)
                    row, vec = summarize_case(info, x[:n], y[:n], z[:n])
                    rows.append(row)
                    components.extend(vec)
                # Independent simultaneous load integration from t=0 on every pair.
                # The first EQ sample must vanish for a continuous forcing at onset.
                check(np.max(abs(ag[eq][0])) < 1e-12, 'earthquake begins at nonzero acceleration')
                total = fw[:, :START+len(y)].copy()
                total[:, START:] -= model.gamma @ ag[eq].T
                ground = np.zeros((START+len(y), 2))
                ground[START:] = ag[eq]
                independent = model.solve(total, ground, independent=True)[START:]
                errors = np.max(abs(independent-z), axis=0) / np.maximum(1e-8, np.max(abs(z), axis=0))
                check(errors.max() < 1e-6, 'simultaneous integration discrepancy')
                direct.append(dict(speed_mps=speed, turbulence=turb, eq=eq,
                   max_U_channel_error=float(errors[:2].max()), max_A_channel_error=float(errors[2:4].max()),
                   max_tendon_channel_error=float(errors[4:].max())))
            print('Checked', speed, turb, 'with 7 two-component records.', flush=True)
    check(len(rows) == 14*len(seen) and len(components) == 5*len(rows), 'pair count')
    checks.update(archived_23_max_rel_error=max(r['rel_error_'+k] for r in check_rows for k in KEYS),
        archived_14_combined_max_rel_error=max(r['rel_error_'+k] for r in check_rows
               if '-' not in (r['wind'], r['eq']) for k in KEYS),
        direct_max_rel_channel_error=max(v for r in direct for k,v in r.items() if k.startswith('max_')),
        wind_count=len(seen), pairs=len(rows)//2, additional_pairs=len(rows)//2-14,
        common_s=[30, 109.995], evaluation_windows_per_pair=2)
    for filename, content in [('baseline23.csv', check_rows), ('wind_full.csv', wind_results),
                              ('pairs.csv', rows), ('peak_components.csv', components),
                              ('wind_groups.csv', wind_group(rows)), ('record_groups.csv', record_group(rows)),
                              ('direct_checks.csv', direct)]:
        table(out/filename, content)
    (out/'verification.json').write_bytes((json.dumps(checks, indent=2)+'\n').encode())
    print('Verified', checks['pairs'], 'pairs. Max relative discrepancy against archived controls',
          checks['archived_23_max_rel_error'], 'and simultaneous integration',
          checks['direct_max_rel_channel_error'])


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--rom', required=True, type=Path, help='simplified-study/2026-12-03 folder')
    cli.add_argument('--archive', required=True, type=Path, help='higher-seismic-candidate-INPs.zip')
    cli.add_argument('--out', required=True, type=Path, help='new results folder')
    cli.add_argument('--wind', nargs='*', type=Path, default=[], help='additional wind NPZ files')
    cli.add_argument('--signed-dir', type=Path, help='optional full signed .npy response directory')
    run(cli.parse_args())
