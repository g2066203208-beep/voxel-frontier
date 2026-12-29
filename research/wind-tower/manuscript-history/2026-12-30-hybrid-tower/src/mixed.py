"""Jointly choose 0.25-s blocks for three cuts and two monitored stress zones.

Every complete block contains one cut output and five fine stress samples. The
last block contains only available regular samples. Rows have no interpolation
or zero padding. The front end reads equivalent response increments in Pa.
The publishable archive retains near-controlling quadratic curves (no accelerograms).
"""

from __future__ import annotations

import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
from itertools import islice
from pathlib import Path

import numpy as np

from envelope import coefficients, envelope, max_arc, value, worst
from joint_channels import E_MIN, Channel, deviatoric, solve
from study import INPUT, OUT, idx_txt, names, rows, write_to


def decode(text):
    return tuple(int(x) for x in text.split())


class Group:
    """Many components share one time-block decision; no zero-valued placeholders."""

    def __init__(self, qs, block, n, scale, source=None):
        self.q = qs
        self.block = block
        self.n = int(n)
        self.scale = float(scale)
        self.source = source
        self.env = envelope(qs)
        if len(block) != len(qs) or block.min() < 0 or block.max() >= n:
            raise ValueError("invalid time-block index")

    def cell(self, s, eps=0.01):
        v = value(self.q, s)
        im = self.block[v >= (1.0 - eps) ** 2 * v.max() - 3e-13]
        mask = np.bincount(im, minlength=self.n) > 0
        return int.from_bytes(np.packbits(mask, bitorder="little").tobytes(), "little")

    def gap(self, chosen):
        if self.peak_frames().issubset(chosen):
            return 0.0, 0.0
        keep = np.zeros(self.n, dtype=bool)
        keep[list(chosen)] = True
        idx = np.flatnonzero(keep[self.block])
        if not len(idx):
            return 1.0, 0.0
        return worst(self.q, self.env, idx)[:2]

    def peak_at(self, s):
        y = np.zeros(self.n)
        np.maximum.at(y, self.block, value(self.q, s))
        return self.scale * np.sqrt(y)

    def peak_frames(self):
        return {int(self.block[i]) for l, r, i in self.env}

    def compact(self, extra, eps=0.01):
        """Remove individual curves provably more than eps low for all r.

        Keep all curves from baseline blocks when needed, so their losses, even
        when > eps, can still be measured without relying on the eligibility cut.
        """
        frontier = np.full(len(self.q), -np.inf)
        for l, r, k in self.env:
            gap = max_arc(self.q - (1.0 - eps) ** 2 * self.q[k], l, r)
            np.maximum(frontier, gap, out=frontier)
        mask = frontier >= -1.0e-10
        for i in sorted(extra):
            idx = np.flatnonzero(self.block == i)
            if len(idx):
                env = envelope(self.q[idx])
                mask[idx[[k for l, r, k in env]]] = True
        discarded = float(frontier[~mask].max()) if not mask.all() else -1.0
        return Group(self.q[mask], self.block[mask], self.n, self.scale, self.source[mask]), discarded

    def data(self):
        return np.column_stack((self.block, self.source, self.q))


def from_raw(w, e, zone, n):
    a = w[:, zone]
    b = e[:, zone]
    ntime, k, c = a.shape
    q, scale = coefficients((a + E_MIN * b).reshape(-1, c), (a + b).reshape(-1, c))
    block = np.repeat(np.arange(ntime) // 5, k)
    labels = np.repeat(np.arange(ntime), k) * 48 + np.tile(np.flatnonzero(zone), ntime)
    if (ntime + 4) // 5 != n:
        raise ValueError("inconsistent regular time grids")
    return Group(q, block, n, scale, labels)


def make_index(table):
    with table.open(encoding="utf-8", newline="") as f:
        return {x["case"]: x for x in csv.DictReader(f)}


def run_item(item):
    key, w, e, a0, a1, mask, base, mode = item
    n = len(w)
    nm = names(key)
    m = [Channel(w[:, j : j + 1], e[:, j : j + 1]) for j in range(3)]
    old = decode(base["frames_joint"])
    mb = decode(base["frames_m"])
    exm = set.union(*(x.peak_frames() for x in m))
    extra = set(old) | set(mb) | exm
    # Physical coefficient range used in the three corresponding intensities.
    beta = [0.3125, 0.55, 1.0]
    joints = []
    support = []
    raw = []
    archive = {}
    diagnostics = []
    for iz, part in enumerate(["inner", "outer"]):
        if mode == "produce":
            full = from_raw(a0, a1, mask if iz == 0 else ~mask, n)
            subset, discarded = full.compact(extra)
            archive[part] = subset.data()
            archive[part + "_info"] = np.array([full.scale, discarded, len(full.q)])
            raw.append(full)
            for r in beta:
                s = (r - E_MIN) / (1.0 - E_MIN)
                v = np.sqrt(np.maximum(0.0, value(full.q, s))) * full.scale
                f = full.source // 48
                reg = (f % 5) == 0
                t = v.argmax()
                V = v[t]
                Y = v[reg].max()
                skip = np.isin(full.block, old)
                B = v[reg & skip].max()
                F = v[skip].max()
                diagnostics.append(
                    dict(
                        case=nm,
                        zone=part,
                        r=r,
                        full_MPa=V,
                        full_t=key[3] + 0.05 * f[t],
                        ip_index=int(full.source[t] % 48),
                        coarse_MPa=Y,
                        coarse_selected_MPa=B,
                        block_selected_MPa=F,
                        sampling_pct=(1 - Y / V) * 100,
                        screen_pct=(1 - B / Y) * 100,
                        combined_pct=(1 - B / V) * 100,
                        refine_pct=(1 - F / V) * 100,
                    )
                )
        else:
            a = a0[part]
            sc, discarded, nraw = a0[part + "_info"]
            subset = Group(a[:, 2:], a[:, 0].astype(int), n, sc, a[:, 1].astype(int))
            if not (discarded < -1.0e-10):
                raise ValueError("unverified retention")
        if not (discarded < -1.0e-10):
            raise ArithmeticError("insufficient margin")
        support.append(discarded)
        joints.append(subset)
    channels = m + joints
    pick, low, disjoint, it = solve(channels)
    checks = []
    for ix, (bmask, (j, s)) in enumerate(low.items()):
        checks.append(
            dict(
                case=nm,
                channel=["C31", "FL", "S01", "inner", "outer"][j],
                r=E_MIN + s * (1 - E_MIN),
                rank=ix,
                disjoint=int(ix in disjoint),
                eligible=idx_txt(k for k in range(n) if bmask & (1 << k)),
            )
        )
    gaps = lambda c, k: max(x.gap(k)[0] for x in c)
    fullk = set.union(*(c.peak_frames() for c in channels))
    if mode == "produce":
        # A direct comparison covers every raw component, including discarded curves.
        for group in [mb, old, exm, pick]:
            if abs(gaps(raw, group) - gaps(joints, group)) > 1.0e-8:
                raise ArithmeticError(f"compact mismatch {nm}")
        for l in low.values():
            j, s = l
            if j >= 3 and raw[j - 3].cell(s) != joints[j - 3].cell(s):
                raise ArithmeticError("witness disagreement")
        for row in diagnostics:
            c = raw[int(row["zone"] == "outer")]
            s = (row["r"] - E_MIN) / (1.0 - E_MIN)
            sel = np.isin(c.block, pick)
            target = np.sqrt(np.maximum(value(c.q[sel], s).max(), 0.0)) * c.scale
            row["adapted_MPa"] = target
            row["adapted_pct"] = 100 * (1 - target / row["full_MPa"])
    fineCount = len(a0) if mode == "produce" else int(a0["ntime"].item())
    archive["ntime"] = np.array(fineCount)
    if not 5 * (n - 1) < fineCount <= 5 * n:
        raise ValueError("invalid lengths")
    outcome = dict(
        case=nm,
        speed=key[0][1:3],
        n_coarse=n,
        n_fine=fineCount,
        n_moment=len(mb),
        n_coarse_joint=len(old),
        n_exact_moment=len(exm),
        n_exact_blocks=len(fullk),
        n_opt=len(pick),
        fine_samples=sum(min(5, fineCount - 5 * k) for k in pick),
        moment_as_blocks_loss=100 * gaps(joints, mb),
        exact_m_as_blocks_loss=100 * gaps(joints, exm),
        point_as_blocks_loss=100 * gaps(joints, old),
        joint_local_loss=100 * gaps(joints, pick),
        joint_moment_loss=100 * gaps(m, pick),
        disjoint=len(disjoint),
        n_masks=len(low),
        iterations=it,
        n_curves=sum(len(z.q) for z in joints),
        discarded_upper=max(support),
        picked=idx_txt(pick),
    )
    if max(outcome["joint_local_loss"], outcome["joint_moment_loss"]) > 1.0000001:
        raise ArithmeticError("budget violated")
    return outcome, checks, archive, diagnostics


def inputs(mode, dir0, path, limit):
    ref = make_index(dir0 / "joint.csv")
    with np.load(path, allow_pickle=False) as z:
        if mode == "produce":
            inside = z["inside"]
            g = z["g"]
            cache = {k: z[k] for k in z.files if k[0] in "RW"}
        for key, w, e in islice(rows(), limit):
            nm = names(key)
            if mode == "produce":
                start = (key[3] - 30) * 20
                d = cache[key[1]].astype(float) * (1 if key[2] == 0 else -1) / 1e6
                a = cache[key[0]][start : start + len(d)].astype(float) / 1e6 + g
                yield key, w, e, deviatoric(a), deviatoric(d), inside, ref[nm], mode
            else:
                arc = {
                    k: z[nm + "_" + k]
                    for k in ["inner", "outer", "inner_info", "outer_info", "ntime"]
                }
                yield key, w, e, arc, None, None, ref[nm], mode


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--workers", type=int, default=1)
    p.add_argument("--response", type=Path)
    p.add_argument("--archive", type=Path, default=INPUT / "stress_frontier.npz")
    p.add_argument("--reference", type=Path, default=OUT)
    p.add_argument("--result-dir", type=Path, default=OUT)
    p.add_argument("--limit", type=int, default=None)
    cfg = p.parse_args()
    mode = "produce" if cfg.response else "read"
    cases = inputs(mode, cfg.reference, cfg.response or cfg.archive, cfg.limit)
    table = []
    audit = []
    arc = {}
    diag = []
    # Bounded batches of full arrays keep the working set below 1 GB per worker.
    from itertools import islice as chunk

    with ProcessPoolExecutor(cfg.workers) as ex:
        while True:
            batch = list(chunk(cases, max(2, cfg.workers * 2)))
            if not batch:
                break
            for one, checks, archive, ticks in ex.map(run_item, batch):
                table.append(one)
                audit.extend(checks)
                diag.extend(ticks)
                if mode == "produce":
                    for k, v in archive.items():
                        arc[one["case"] + "_" + k] = v
                if len(table) % 25 == 0 or len(table) == 1:
                    print(len(table), one["case"], one["n_opt"], one["n_curves"], flush=True)
    if mode == "produce":
        np.savez_compressed(cfg.archive, **arc)
        write_to(cfg.result_dir, "timing_detail", diag)
    write_to(cfg.result_dir, "mixed_blocks", table)
    write_to(cfg.result_dir, "mixed_witness", audit)
    print(len(table), "sets verified")


if __name__ == "__main__":
    main()
