"""Check saved signed histories and every pair, without rerunning the model."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np

ARCHIVED_COMBINATIONS = '084193f9f5791bafec32bde0902d6cfbab2f94509950bd65539afa608b9e359f'


def read(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def require(condition, tag):
    if not condition:
        raise ValueError(tag)


def sha(file):
    with file.open('rb') as fp:
        return hashlib.file_digest(fp, 'sha256').hexdigest()


def response(hist):
    return np.column_stack([np.abs(hist[:, i]+1j*hist[:, i+1]) for i in (0, 2)] +
                           [hist[:, 4:].max(axis=1)])


def verify(folder, signed, archive):
    info = json.loads((folder/'verification.json').read_text())
    require(sha(archive) == ARCHIVED_COMBINATIONS, 'reference table')
    hist = {}
    for name, meta in info['signed_histories'].items():
        p = signed/name
        require(sha(p) == meta['sha256'], name)
        array = np.load(p, mmap_mode='r', allow_pickle=False)
        require(list(array.shape) == meta['shape'], name)
        hist[p.stem] = array
    ref = {(r['wind'], r['eq']): r for r in read(archive)
           if r['scenario'] == 'BASE' and float(r['damping']) == .01 and float(r['onset_s']) == 30}
    require(len(ref) == 14, 'reference combinations')
    key = lambda r: (r['window'], r['speed_mps'], r['turbulence'], r['eq'])
    rows = read(folder/'pairs.csv')
    require(len(rows) == len({key(r) for r in rows}) == 2*info['pairs'], 'unique pair windows')
    parts = read(folder/'peak_components.csv')
    grouped = {}
    for v in parts:
        grouped.setdefault(key(v), []).append(v)
    segments, replay_errors, archived = [], [], 0
    metrics = ['U_m', 'A_ms2', 'tendon_delta_MPa']
    for row in rows:
        k = key(row)
        window, speed, wind, eq = k
        length = len(hist[eq]) if window == 'event' else 16000
        require(int(row['samples']) == length and float(row['start_s']) == 30 and
                float(row['end_s']) == (5999+length)/200, k)
        w = hist['W_'+speed+'_'+wind][6000:6000+length]
        e = hist[eq][:length]
        y = w+e
        require(w.shape == e.shape == (length, 40), k)
        for label, values in [('', y), ('wind_', w), ('eq_', e)]:
            peaks = response(values).max(axis=0)
            for j, name in enumerate(metrics):
                segments.append(float(abs(peaks[j]-float(row[label+name]))))
        peakidx = response(y).argmax(axis=0)
        strand = y[peakidx[-1], 4:].argmax()+1
        require(int(row['tendon_1based']) == strand, k)
        for name, i in zip(metrics, peakidx):
            require(float(row[name+'_time_s']) == (6000+i)/200, k)
            change = 100*(float(row[name])/float(row['wind_'+name])-1)
            require(abs(float(row[name+'_change_pct'])-change) < 1e-10, k)
        require(len(grouped[k]) == 5, k)
        for v in grouped[k]:
            j = metrics.index(v['metric'])
            idx = peakidx[j]
            col = 2*j+['X', 'Z'].index(v['axis_or_tendon']) if j < 2 else 3+strand
            if j == 2:
                require(v['axis_or_tendon'] == 'PT%02d' % strand, k)
            require(float(v['time_s']) == (6000+idx)/200, k)
            for field, data in [('wind_at_peak', w), ('quake_at_peak', e), ('sum_at_peak', y)]:
                require(abs(float(v[field])-data[idx, col]) < 1e-10, (k, field))
        if window == 'event' and speed == '11.4':
            archived += 1
            old = ref[wind, eq]
            for field, t in zip(metrics, ('U_time_s', 'A_time_s', 'tendon_time_s')):
                for prefix in ('', 'wind_', 'eq_'):
                    name = prefix+field
                    replay_errors.append(abs(float(row[name])/float(old[name])-1))
                require(abs(float(row[field+'_time_s'])-float(old[t])) < 1e-8, k)
            require(int(old['tendon_column_1based']) == strand, k)
    require(archived == 14 and max(replay_errors) < 1e-7 and max(segments) < 1e-8, 'peak errors')
    for block in read(folder/'wind_groups.csv'):
        k = (block['window'], block['speed_mps'], block['turbulence'])
        group = [r for r in rows if key(r)[:3] == k]
        metric = block['metric']
        top = max(group, key=lambda r: float(r[metric]))
        require(len(group) == 7 and block['controlling_eq'] == top['eq'] and
                block['envelope'] == top[metric] and int(block['count_above_wind']) ==
                sum(float(r[metric]) > float(r['wind_'+metric]) for r in group), k)
    for block in read(folder/'record_groups.csv'):
        group = [r for r in rows if r['window'] == block['window'] and r['eq'] == block['eq']
                 and block['turbulence_group'] in ('both', r['turbulence'])]
        metric = block['metric']
        top = max(group, key=lambda r: float(r[metric]))
        require(len(group) == int(block['wind_samples']) and top['speed_mps'] ==
                block['controlling_speed_mps'] and top['turbulence'] == block['controlling_turbulence']
                and block['envelope'] == top[metric], block)
    result = dict(wind_count=info['wind_count'], pairs=info['pairs'], pair_window_rows=len(rows),
        saved_histories=len(hist), peak_components_checked=len(parts),
        scalar_peaks_checked=len(segments), max_abs_peak_error=max(segments),
        archived_same_window_rows=archived, archived_values_checked=len(replay_errors),
        archived_max_rel_error=max(replay_errors), archived_peak_times_checked=42,
        archived_control_tendons_checked=14, archived_table_sha256=ARCHIVED_COMBINATIONS,
        script_sha256=sha(Path(__file__)), solver_invoked=False)
    (folder/'readback.json').write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('results', type=Path)
    parser.add_argument('signed_dir', type=Path)
    parser.add_argument('baseline_archive_csv', type=Path)
    args = parser.parse_args()
    verify(args.results, args.signed_dir, args.baseline_archive_csv)
