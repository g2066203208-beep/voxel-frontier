"""Chapter 4. Conditional-mean Shapley analysis independent of the Helmert implementation."""

from math import comb, prod
from itertools import combinations
from pathlib import Path
import numpy as np
import pandas as pd

DATA = Path(__file__).resolve().parents[1] / "data"
MEASURE = ["U", "A", "S01", "inner", "outer", "C31"]
FACTORS = ["record", "intensity", "angle", "onset"]


def shares(y):
    """Last dimension stacks outcomes. The design is a product of uniform empirical laws."""
    d = y.ndim - 1
    assert d >= 2 and np.isfinite(y).all()
    axes = tuple(range(d))
    var = y.var(tuple(axes))
    if np.any(var <= 0):
        raise ValueError("zero variance in at least one response")
    v = {}
    for k in range(d + 1):
        for subset in combinations(axes, k):
            left = tuple(i for i in axes if i not in subset)
            m = y.mean(left)
            v[frozenset(subset)] = m.reshape(-1, len(var)).var(0) / var
    alloc = []
    for i in axes:
        marg = [
            (v[s | {i}] - a) / (d * comb(d - 1, len(s)))
            for s, a in v.items()
            if i not in s
        ]
        alloc.append(sum(marg))
    s = np.stack(alloc, axis=0)
    main = np.stack([v[frozenset([i])] for i in axes])
    total = np.stack([1 - v[frozenset(axes) - {i}] for i in axes])
    np.testing.assert_allclose(s.sum(0), 1, atol=1e-10)
    assert np.all(main <= s + 1e-10) and np.all(s <= total + 1e-10)
    return 100 * s, 100 * main, 100 * total


def array(q, cols, names):
    j = q.set_index(cols).sort_index()
    shape = [q[c].nunique() for c in cols]
    if not (j.index.is_unique and prod(shape) == len(j)):
        raise ValueError(cols)
    return j[names].to_numpy().reshape(*shape, len(names))


def wind25():
    q = pd.read_csv(DATA / "wind25.csv")
    r = pd.read_csv(DATA / "wind25_M.csv")
    s = pd.read_csv(DATA / "wind_time.csv")
    rows = []
    for k, g in q.groupby("metric"):
        assert set(g.idx) == set(range(1, 7))
        a, b = abs(g.ref.values), abs(g.test.values)
        rows.append(ratios(k, a, b))
    for k in ["M112", "M0"]:
        p = r.pivot(index="seed", columns="kind", values=k)
        rows.append(ratios(k, p.NTM.to_numpy(), p.ETM.to_numpy()))
    for k in ("FL_dM_MNm", "inner_VM_MPa", "outer_VM_MPa"):
        g = q[q.metric == k].sort_values("idx")
        if k == "FL_dM_MNm":
            s["ref_peak"] = g.ref.to_numpy()
            s["test_peak"] = g.test.to_numpy()
            for m in ("ref", "test"):
                s[m + "_miss_pct"] = 100 * (1 - s[m + "_MNm"] / s[m + "_peak"])
            s["reversal"] = (s.test_peak - s.ref_peak) * (s.test_MNm - s.ref_MNm) < 0
            assert s.reversal.sum() == 2
            s.to_csv(DATA / "peak_check.csv", index=False)
    pd.DataFrame(rows).to_csv(DATA / "wind_stats.csv", index=False)


def ratios(k, a, b):
    g = np.log(b / a)
    loo = 100 * np.expm1((g.sum() - g) / 5)
    return dict(
        metric=k,
        NTM=np.median(a),
        ETM=np.median(b),
        G=100 * np.expm1(g.mean()),
        positive=sum(g > 0),
        min_without=loo.min(),
        max_without=loo.max(),
        min_pct=100 * np.expm1(g.min()),
        max_pct=100 * np.expm1(g.max()),
    )


def main():
    wind25()
    q = pd.read_csv(DATA / "loads7308.csv.gz")
    assert len(q) == 7308
    rows = []
    influence = []
    groups = [
        ("run", q[q.alpha.isin([0.118, 0.297])], ["speed", "seed_or_kind", "alpha"]),
        ("reference", q[(q.alpha == 0.2) & (q.seed_or_kind == "NTM")], ["speed"]),
        ("park40", q[q.speed == 40], ["seed_or_kind", "yaw"]),
        ("park50", q[q.speed == 50], ["seed_or_kind", "yaw"]),
        ("original", q[q.alpha.eq(0.2) & q.speed.ne(11.4)], ["speed", "seed_or_kind"]),
        ("rated", q[q.speed.eq(11.4)], []),
    ]
    for group, t, w in groups:
        for intensity in ["all", "6", "7", "8"]:
            p = t if intensity == "all" else t[t.intensity == int(intensity)]
            features = (
                FACTORS + w
                if intensity == "all"
                else [a for a in FACTORS if a != "intensity"] + w
            )
            cols = [b + "_" + v for b in ("full", "common") for v in MEASURE]
            y = array(p, features, cols)
            labels = sorted(p.record.unique())
            s, m, z = shares(y)
            loo = np.stack([shares(np.delete(y, i, axis=0))[0] for i in range(7)])
            for j, col in enumerate(cols):
                window, outcome = col.split("_")
                keys = dict(
                    group=group,
                    levels=intensity,
                    window=window,
                    metric=outcome,
                    n=len(p),
                )
                for i, f in enumerate(features):
                    rows.append(
                        dict(
                            **keys,
                            factor=f,
                            share=s[i, j],
                            main=m[i, j],
                            total=z[i, j],
                            stays_top=(loo[:, :, j].argmax(1) == i).sum(),
                            loo_min=loo[:, i, j].min(),
                            loo_max=loo[:, i, j].max(),
                        )
                    )
                for i, name in enumerate(labels):
                    k = loo[i, :, j].argmax()
                    influence.append(
                        dict(
                            **keys,
                            omit=name,
                            top=features[k],
                            top_share=loo[i, k, j],
                            record_share=loo[i, 0, j],
                        )
                    )
    pd.DataFrame(rows).to_csv(
        DATA / "sensitivity.csv", index=False, float_format="%.10g"
    )
    pd.DataFrame(influence).to_csv(
        DATA / "record_influence.csv", index=False, float_format="%.10g"
    )
    print(len(rows), "allocations,", len(influence), "leave-out checks.")


if __name__ == "__main__":
    main()
