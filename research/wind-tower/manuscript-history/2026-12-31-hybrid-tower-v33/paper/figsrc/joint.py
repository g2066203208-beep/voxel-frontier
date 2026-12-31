"""Check the local material, discretization and contact comparisons in Chapter 5."""

from pathlib import Path
import numpy as np
import pandas as pd

DATA = Path(__file__).resolve().parents[1] / "data"


def read(k):
    return pd.read_csv(DATA / (k + ".csv"))


def check():
    r = read("central7").set_index("metric")
    a = read("section7")
    for g, p in a.groupby("step"):
        r.loc[g + "_down_mm"] = (
            p.set_index("case")
            .inner_down_relative_to_r1985_mm.rename(index={"A100": "P100"})
            .reindex(r.columns)
        )
    d = r[["P100"]].copy()
    for k in ["ES01_", "EC31_", "P"]:
        d[k + "_central"] = (r[k + "101"] - r[k + "99"]) / (0.02 * d.P100)
        d[k + "_negative"] = (d.P100 - r[k + "99"]) / (0.01 * d.P100)
        d[k + "_positive"] = (r[k + "101"] - d.P100) / (0.01 * d.P100)
    assert d.notna().all().all()
    d.to_csv(DATA / "elasticities.csv")
    u = read("compare5")
    np.testing.assert_allclose(
        100 * (u.trial / u.reference - 1), u.change_pct, atol=1e-10
    )
    assert u.groupby("metric").reference.std().max() < 1e-8
    w = u.pivot(columns="metric", index="case", values="change_pct")
    w.to_csv(DATA / "wall_stats.csv")
    s = read("concrete_nominal")
    np.testing.assert_allclose(
        100 * (s.index_C70 / s.index_C65 - 1), s.change_pct, atol=1e-9
    )
    np.testing.assert_allclose(
        s.delta_strength_reference_part + s.delta_demand_part,
        s.index_C70 - s.index_C65,
        atol=1e-13,
    )
    q = read("history3")
    e = read("locations")
    b = read("coincident")
    cols = [
        "C31_t_MPa",
        "C31_c_abs_MPa",
        "steel_MPa",
        "inner_MPa",
        "outer_MPa",
        "top_U_m",
        "M112_MNm",
        "PT_MN",
    ]
    for case, g in q.groupby("load"):
        for _, ee in e[e.load == case].iterrows():
            np.testing.assert_allclose(
                g[ee.quantity].max(), abs(ee.value_signed_MPa), atol=0.000001
            )
    g = q.query("common_t_s>=30")
    assert g.groupby("load").size().nunique() == 1
    w = g.set_index(["load", "frame"])[cols]
    idx = b[b.common_t_s >= 30].set_index(["load", "frame"])[cols]
    np.testing.assert_allclose(w.loc[idx.index], idx)
    g.groupby("load")[cols].max().to_csv(DATA / "coincident_max.csv")
    g = g.query('load=="WE"')
    p = g[g.common_t_s.isin([59.25, 60.50, 93.50, 134])].set_index("common_t_s")[cols]
    (100 * (1 - p / g[cols].max())).to_csv(DATA / "coincident_miss.csv")
    t = read("bearing_tension")
    np.testing.assert_allclose(t.S, (t.high - t.low) / (0.02 * t.reference), atol=1e-6)
    zz = read("bearing_static")
    z = zz[zz.step_fraction == 1].set_index("case")
    assert len(z) == 4
    print(
        "Shape and material interaction on contact opening",
        z.at["finite", "max_mm"]
        - z.at["finite_elastic", "max_mm"]
        - z.at["original", "max_mm"]
        + z.at["elastic", "max_mm"],
    )
    f = read("joint_nodes")
    assert (
        f.positive_gap_zero_pressure.astype(bool)
        == ((f.COPEN_mm > 0) & (f.CPRESS_MPa == 0))
    ).all()
    assert not f.duplicated(["job", "node31"]).any()
    assert f.groupby("job").size().tolist() == [144, 144]
    assert f.groupby("job").positive_gap_zero_pressure.sum().tolist() == [0, 91]
    print("Chapter 5 comparisons checked.")


if __name__ == "__main__":
    check()
