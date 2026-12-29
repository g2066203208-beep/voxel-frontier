"""Reconstruct 0.25-s joint selections from the verified response-curve archive."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from itertools import islice
from pathlib import Path

import numpy as np

from envelope import coefficients, solve_shared
from joint_channels import E_MIN, Channel, analyze, deviatoric
from mixed import Group
from study import INPUT, OUT, names, rows, write_to


def prepare(cfg):
    with np.load(cfg.response or cfg.archive, allow_pickle=False) as z:
        if cfg.response:
            inside = z["inside"]
            g = z["g"]
            data = {k: z[k] for k in z.files if k[0] in "RW"}
        for key, w, e in rows():
            name = names(key)
            if cfg.response:
                a = (key[3] - 30) * 20
                x = g + data[key[0]][a : a + len(e) * 5 : 5].astype(float) / 1.0e6
                y = data[key[1]][::5].astype(float) * (1 if key[2] == 0 else -1) / 1.0e6
                if x.shape != y.shape:
                    raise ValueError("invalid stress series")
                yield key, w, e, deviatoric(x), deviatoric(y), inside
            else:
                yield (
                    key,
                    w,
                    e,
                    {k: z[name + "_" + k] for k in ["inner", "inner_info", "outer", "outer_info"]},
                    None,
                    None,
                )


def one(args):
    key, w, e, ipw, ipe, inside = args
    n = len(w)
    chunk = {}
    z = []
    if inside is not None:
        m = [Channel(w[:, j : j + 1], e[:, j : j + 1]) for j in range(3)]
        selected = solve_shared([v.q for v in m], [v.env for v in m], 0.01)["chosen"]
        extra = set.union(set(selected), *(x.peak_frames() for x in m))
        extra.add(int(np.argmax(np.linalg.norm(w[:, 1] + e[:, 1], axis=1))))
        for name, mask in zip(["inner", "outer"], [inside, ~inside]):
            x = ipw[:, mask]
            y = ipe[:, mask]
            q, scale = coefficients((x + E_MIN * y).reshape(-1, 5), (x + y).reshape(-1, 5))
            ib = np.repeat(np.arange(n), mask.sum())
            source = ib * 48 + np.tile(np.flatnonzero(mask), n)
            full = Group(q, ib, n, scale, source)
            small, cap = full.compact(extra)
            chunk[name] = small.data()
            chunk[name + "_info"] = np.array([scale, cap, len(q)])
            z.append(small)
    else:
        for name in ["inner", "outer"]:
            vals = ipw[name]
            scale, gap, nraw = ipw[name + "_info"]
            if gap >= -1.0e-10:
                raise ValueError("unsafe compression")
            z.append(Group(vals[:, 2:], vals[:, 0].astype(int), n, scale, vals[:, 1].astype(int)))
    out, checks = analyze(args, z)
    if inside is not None:
        full, _ = analyze(args)
        for k, v in out.items():
            if isinstance(v, (float, np.floating)):
                if abs(v - full[k]) > 2.0e-7:
                    raise ArithmeticError((k, v, full[k]))
            elif v != full[k]:
                raise ArithmeticError((k, v, full[k]))
    return out, checks, chunk


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--workers", type=int, default=1)
    p.add_argument("--archive", type=Path, default=INPUT / "stress_coarse.npz")
    p.add_argument("--response", type=Path)
    p.add_argument("--result-dir", type=Path, default=OUT)
    cfg = p.parse_args()
    data = prepare(cfg)
    out = []
    audit = []
    archive = {}
    with ProcessPoolExecutor(cfg.workers) as ex:
        while True:
            batch = list(islice(data, 3 * cfg.workers))
            if not batch:
                break
            for a, b, c in ex.map(one, batch):
                out.append(a)
                audit.extend(b)
                for k, item in c.items():
                    archive[a["case"] + "_" + k] = item
                if len(out) % 100 == 0:
                    print(len(out), "checked", flush=True)
    if cfg.response:
        np.savez_compressed(cfg.archive, **archive)
    write_to(cfg.result_dir, "joint", out)
    write_to(cfg.result_dir, "joint_witness", audit)
    print(len(out), "0.25 s evaluations")


if __name__ == "__main__":
    main()
