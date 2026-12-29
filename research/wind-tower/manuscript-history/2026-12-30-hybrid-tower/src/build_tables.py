"""Rebuild the primary summary tables from the case-specific outputs."""

import argparse
from pathlib import Path

import pandas as pd

from study import OUT


def stats(a):
    return dict(
        N=len(a),
        frame_median=a.n_pick.median(),
        frame95=a.n_pick.quantile(0.95),
        frame_max=a.n_pick.max(),
        total_frames=a.n_pick.sum(),
        median_miss=a.worst_pct.median(),
        q95_miss=a.worst_pct.quantile(0.95),
        max_miss=a.worst_pct.max(),
        over1=(a.worst_pct > 1 + 1e-7).sum(),
        over2=(a.worst_pct > 2 + 1.0e-7).sum(),
        over5=(a.worst_pct > 5 + 1e-7).sum(),
        ex=a.loc[a.worst_pct.idxmax(), "case"],
    )


def main(d):
    def read(k):
        return pd.read_csv(d / (k + ".csv"))

    scenarios = read("scenarios")
    if len(scenarios) != 630 or not scenarios.case.is_unique:
        raise ValueError("case inventory mismatch")
    p = read("sampling").merge(scenarios[["case", "speed"]], on="case", validate="many_to_one")
    limits = read("robustness")
    totals = []
    checks = []
    for speed in (50, 40, 0):
        table = p[p.speed == speed] if speed else p
        s = scenarios[scenarios.speed == speed] if speed else scenarios
        lt = limits[limits.speed == speed] if speed else limits
        for method, group in table.groupby("method", sort=False):
            totals.append(dict(method=method, **stats(group), speed=speed))
        joint = read("joint")
        multi = read("mixed_blocks")
        if speed:
            joint = joint[joint.speed == speed]
            multi = multi[multi.speed == speed]

        def loss(method: str, values, nrows, speed=speed, n=len(s)):
            checks.append(
                dict(
                    speed=speed,
                    n=n,
                    method=method,
                    n_total=int(nrows.sum()),
                    mean=nrows.mean(),
                    median=nrows.median(),
                    k_min=nrows.min(),
                    k_max=nrows.max(),
                    failure_count=int((values > 1.0000001).sum()),
                    p95_pct=values.quantile(0.95),
                    max_pct=values.max(),
                )
            )

        for method in [
            "grid3",
            "grid9",
            "pareto2",
            "pareto3",
            "exact",
            "min1",
            "min2",
            "min5",
            "FL_min1",
        ]:
            c = table[table.method == method]
            loss(method, c.worst_pct, c.n_pick)
        loss("matched_minimax9", lt.mm9_hi_pct, lt.n_grid9)
        loss("m_beta", joint.m_local_pct, joint.n_moment)
        loss("exact_m_beta", joint.exact_m_local_pct, joint.n_exact_m)
        loss("common_quarter", joint[["joint_local_pct", "joint_M_pct"]].max(axis=1), joint.n_joint)
        loss("exact_m_blocks", multi.exact_m_as_blocks_loss, multi.n_exact_moment)
        loss("refine_quarter", multi.point_as_blocks_loss, multi.n_coarse_joint)
        loss(
            "mixed_blocks", multi[["joint_moment_loss", "joint_local_loss"]].max(axis=1), multi.n_opt
        )
    pd.DataFrame(totals).to_csv(d / "method_summary.csv", index=False)
    pd.DataFrame(checks).to_csv(d / "selection_summary.csv", index=False)
    t = read("field_transfer")
    grouped = (
        t.groupby(["target", "band", "method"])
        .agg(
            n=("time_s", "size"),
            mean_RMSE=("linear_RMSE_MPa", "mean"),
            max_RMSE=("linear_RMSE_MPa", "max"),
            mean_membrane_MAE=("membrane_mae", "mean"),
            mean_bending_MAE=("bend_mae", "mean"),
            largest_local_error=("linear_error_max_MPa", "max"),
        )
        .reset_index()
    )
    grouped.to_csv(d / "structure_summary.csv", index=False)
    a = read("verified_mixed")
    b = read("verification")
    for file, select in [(a, "n_selected"), (b, "selected")]:
        if len(file) != 630 or not file.case.is_unique or (file[select] != file.lower_bound).any():
            raise ArithmeticError("missing lower bound")
        if file.max_normalized_residual.max() >= 0:
            raise ArithmeticError("no strict residual")
    print("Verified lower and upper bounds for both 630-case inventories.")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--result-dir", type=Path, default=OUT)
    main(p.parse_args().result_dir)
