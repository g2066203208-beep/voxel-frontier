"""Transfer OpenFAST inertial rotor loads and tower endpoint forces into the archived BF8 basis.

First check both rated wind cases against 150 archived amplitude curves. No solver is used.
"""
import struct
from bf8_pair import (ARCHIVE, ROM, Path, argparse, archived_wind, check, hashlib,
                      json, np, sha, table, zipfile)

HUB = np.array([0., 161.36880577351, -7.0729823564514])
RP = np.array([0., 160., 0.])
TIME = np.arange(12000)*.05
RATED = {'NTM': '781a0de9d31d63ae3341165ee892ef01082f141ca405576814ba0fe0eac4f79a',
         '1ETM': 'af6db9d02c6a886689b8ae429b0ac3778d3a27c947f8f58883cbb5566c09d049'}
TOWER = {
    '11.4-1ETM': 'dc2dc14522d0e7f307e1bc45d076ef4ac0f6e28b0e42526f4cf4756f9d40c624',
    '11.4-NTM': '0d70ec9b653df881a7e5c2a56d1cd66ddfebe6acf815b7279743749dd773cec8',
    '19.20214-1ETM': '74555de2b90c3fbb9f1fe0af445a44c00c312b0e61dbcc70d1736c26115e0a79',
    '19.20214-NTM': '6c6421d040cce6595e683cc032cee35f4bc3af4b405a7cdcf446f3eb84401439',
    '9.343881-1ETM': '6ab0df9e985982d85d1cf9e7bbbb0bb41f3fb8b62f86176faeaafd415ec9d7eb',
    '9.343881-NTM': 'd3f72b6c1489efe424025c379f4c4f561bd0d998f48ef68d25c8d849b18d8962',
}


def inertial_loads(b):
    kind, width, n, nt, t0, dt = struct.unpack_from('<hhiidd', b)
    check(kind == 4 and n == 1387 and nt == 12001, 'expected packed 1387-channel OUTB')
    check(abs(t0-100) < 1e-8 and abs(dt-.05) < 1e-9, 'time origin or step')
    scales, shifts = np.frombuffer(b, dtype='<f4', count=2*n, offset=28).reshape(2, n).astype(float)
    start = 28+8*n
    length = struct.unpack_from('<i', b, start)[0]
    check(b'v3.5.3' in b[start+4:start+4+length], 'expected OpenFAST v3.5.3')
    start += 4+length
    head = np.frombuffer(b, dtype='S%d'%width, count=2*(n+1), offset=start).reshape(2,n+1)
    names, units = [[x.decode().strip() for x in row] for row in head]
    check(names[0] == 'Time', 'OUTB time')
    packed = np.frombuffer(b, dtype='<i2', offset=start+2*(n+1)*width).reshape(nt, n)
    keys = ['RtAero'+kind+axis+'i' for kind in 'FM' for axis in 'xyz']
    check(all(names.count(k) == 1 for k in keys), 'missing or duplicated inertial channel')
    indices = np.array([names.index(k) for k in keys])
    check([units[j] for j in indices] == ['(N)']*3+['(N-m)']*3, 'non-SI rotor loads')
    cols = indices-1
    check(np.all(np.isfinite(scales[cols])) and (scales[cols] != 0).all(), 'OUTB scale')
    data = (packed[:, cols].astype(float)-shifts[cols])/scales[cols]
    check(np.isfinite(data).all(), 'nonfinite rotor loads')
    # Actual record spans 100..700 s. The tower archive omits the final sample.
    return t0 + dt*np.arange(nt-1), data[:-1]


def transfer(b, tower, names):
    time, x = inertial_loads(b)
    # R47B then R54 give (y,z,x) in R44. Match R47B's 12-decimal exponential CSV precision.
    raw = x[:, [1,2,0,4,5,3]]
    rotated = np.asarray([[float(format(v, '.12e')) for v in row] for row in raw])
    f, mp = rotated[:, :3], rotated[:, 3:]
    mq = mp + np.cross(HUB-RP, f)
    mr = float(np.max(abs(mp+np.cross(HUB,f) - (mq+np.cross(RP,f)))))
    check(mr < 1e-6, 'moment balance')
    channels = {'R55_RNA_'+k: v for k, v in zip(('FX','FY','FZ','MX','MY','MZ'),
                                               np.column_stack((f, mq)).T)}
    with np.load(tower, allow_pickle=False) as a:
        labels = ['CSEG_%02d'%i for i in range(1, 32)] + ['FLANGE_SOLID'] + ['SSEG_%02d'%i for i in range(1, 5)]
        check(list(a['part']) == labels, '36 segments')
        check(np.max(abs(a['time_s']-time)) < 1e-8 and np.max(abs(time-100-TIME)) < 1e-8,
              'time alignment with tower')
        z = np.stack((a['z_lower_m'], a['z_upper_m']))
        check(abs(z[0,0])<1e-8 and abs(z[1,-1]-158)<1e-8 and (z[1]>z[0]).all() and
              np.max(abs(z[0,1:]-z[1,:-1])) < 1e-6, 'endpoint levels')
        for key, side in [('lower_uv_N','L'), ('upper_uv_N','U')]:
            v = a[key]
            check(v.shape == (12000, 36, 2), key)
            for j in range(36):
                prefix = 'R46_%02d_%s_' % (j+1, side)
                # The original signed CLOAD projection maps D1 to +Z and D3 to -X.
                channels[prefix+'D1'] = v[:,j,0]
                channels[prefix+'D3'] = -v[:,j,1]
    check(len(names) == 150 and set(names) == set(channels), 'BF8 wind basis')
    s = np.minimum(1., TIME/10.)
    values = np.stack([channels[name] for name in names])*(s*s*(3-2*s))
    check(np.isfinite(values).all() and (values[:,0] == 0).all(), 'nonfinite wind or initial load')
    return values, dict(moment_balance_max_Nm=mr,
                        R47B_rounding_abs_max_N_or_Nm=float(np.max(abs(raw-rotated))),
                        RNA_Fxyz_abs_max_N=np.max(abs(values[-6:-3]), axis=1).tolist(),
                        RNA_Mxyz_abs_max_Nm=np.max(abs(values[-3:]), axis=1).tolist())


def run(args):
    args.out.mkdir(exist_ok=True, parents=True)
    args.report.mkdir(exist_ok=True, parents=True)
    simple = args.rom/'inputs/simple_modes.npz'
    check(sha(simple) == ROM['inputs/simple_modes.npz'], 'basis sha256')
    with np.load(simple) as m:
        names = m['names']
    check(sha(args.archive) == ARCHIVE, 'amplitude archive')
    receipt = dict(script_sha256=sha(Path(__file__)), ambient_archive_sha256=ARCHIVE,
                   basis_sha256=sha(simple), nominal_hub_m=HUB.tolist(), reference_point_m=RP.tolist(),
                   mapping='inertial (x,y,z) to R44 (y,z,x); D1=u, D3=-v; cubic 10 s ramp',
                   points=12000, interval_s=.05, actions=[], solver_invoked=False)
    rows = []
    with zipfile.ZipFile(args.archive) as pack:
        rec = {r['case']: r for r in json.loads(pack.read('receipt.json'))['records']
               if r['scenario'] == 'K4_CAP5'}
        for label in ['11.4-NTM','11.4-1ETM']+args.extra:
            check(label in TOWER, 'unknown wind')
            speed, turb = label.split('-')
            folder = 'native-full-'+label
            tower = args.tower/(folder+'_endpoint_loads.npz')
            check(sha(tower) == TOWER[label], 'tower sha256 '+label)
            if speed == '11.4':
                with zipfile.ZipFile(args.rated/('r47b-'+turb+'-outputs.zip')) as z:
                    b = z.read('case/DTU_10MW_RWT.outb')
                check(hashlib.sha256(b).hexdigest() == RATED[turb], 'rated OUTB')
            else:
                work = args.runs/folder
                wind, fast, drag = (json.loads((work/(n+'.json')).read_bytes()) for n in ('wind','fast','tower'))
                check(wind['key']==fast['key']==folder,'key mismatch')
                check(sha(work/'case.bts')==wind['bts_sha256']==fast['bts_sha256']==drag['bts_sha256'], 'mixed wind fields')
                b = (work/'case/DTU_10MW_RWT.outb').read_bytes()
                check(hashlib.sha256(b).hexdigest()==fast['outb_sha256'], 'OUTB hash')
                tower = work/'paired_endpoint_loads.npz'
                check(sha(tower)==drag['npz_sha256'], 'new endpoints')
            values, audit = transfer(b, tower, names)
            audit.update(case=label, archive_tower_sha256=TOWER[label], tower_sha256=sha(tower), outb_sha256=hashlib.sha256(b).hexdigest())
            if speed == '11.4':
                archive = rec[turb+'_EQ04']
                ref = archived_wind(pack, archive, names)
                err = np.max(abs(values-ref), axis=1)
                denominator = np.max(abs(ref), axis=1)
                check((denominator > 0).all(), 'zero reference channel')
                rel = err/denominator
                for i, name in enumerate(names):
                    rows.append(dict(case=label, name=name, reference_peak_abs=denominator[i],
                                     max_abs_error=err[i], max_over_reference_peak=rel[i]))
                print(label, 'max per-channel normalized difference', rel.max(), 'tower', err[:144].max(),
                      'rotor F,M', err[144:147].max(), err[147:].max(), 'at', names[rel.argmax()], flush=True)
                check(rel.max() < 1e-8, 'rated 150-channel comparison')
                audit.update(deck_sha256=archive['new_inp_sha256'], max_channel_error=float(rel.max()),
                             tower_abs_error_N=float(err[:144].max()), rotor_force_abs_error_N=float(err[144:147].max()),
                             rotor_moment_abs_error_Nm=float(err[147:].max()))
            else:
                check(len(rows) == 300, 'must verify both rated controls first')
                dest = args.out/(folder+'.npz')
                np.savez_compressed(dest, names=names, time_s=TIME, values=values, speed_mps=float(speed),
                                    turbulence=turb)
                audit.update(bts_sha256=wind['bts_sha256'],npz=dest.name, npz_sha256=sha(dest))
                print('Prepared', label, dest, flush=True)
            receipt['actions'].append(audit)
    table(args.report/'rated_channel_checks.csv', rows)
    (args.report/'wind_transfer.json').write_bytes((json.dumps(receipt, indent=2)+'\n').encode())


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for opt in ('rom','archive','rated','tower','runs','out','report'):
        cli.add_argument('--'+opt, type=Path, required=True)
    cli.add_argument('--extra', nargs='*', choices=sorted(k for k in TOWER if not k.startswith('11.4-')), default=[])
    params = cli.parse_args()
    check(len(set(params.extra)) == len(params.extra), 'duplicate cases')
    run(params)
