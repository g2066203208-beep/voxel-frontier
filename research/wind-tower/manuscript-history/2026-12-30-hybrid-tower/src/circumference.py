"""Predict changes in cyclic stress fields without fitting to candidate dynamics.

For a fixed radius and local angle, complex order 1 is taken over the repeated
sectors, not over time. The one-third weight is the thickness mean of the square
of a unit-amplitude linear bending profile. It is not an energy density.
"""

import argparse
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from plate_study import STAGES, ZONES, score
from study import INPUT, OUT, write_to


class RepeatedSectors:
    def __init__(self, r, angle, area, zone, N):
        period = 360.0 / N
        g = np.floor(angle / period).astype(int)
        phi = np.radians(angle % period)
        xy = np.column_stack((r * np.cos(phi), r * np.sin(phi)))
        home = xy[g == 0]
        table = []
        bounds = []
        for j in range(N):
            ig = np.flatnonzero(g == j)
            norm, ix = cKDTree(xy[ig]).query(home)
            if len(np.unique(ix)) != len(ig) or len(ig) != len(home):
                raise ValueError("non-bijective match")
            table.append(ig[ix])
            bounds.append(norm.max())
        self.idx = np.stack(table, 1)
        if not np.all(zone[self.idx] == zone[self.idx[:, 0]][:, None]):
            raise ValueError("geometry sector mismatch")
        self.zone = zone[self.idx[:, 0]]
        self.area = area[self.idx].mean(1)
        self.err = float(max(bounds))
        self.N = N
        self.phase = np.exp(2j * np.pi * np.arange(N) / N)
        if self.err > 5e-6:
            raise ValueError(f"large sector mismatch {self.err}")

    def harmonic(self, f):
        x = f[self.idx]
        return (2.0 / self.N) * np.einsum("j,mjc->mc", self.phase.conj(), x)

    def restore(self, f):
        z = (f[:, None, :] * self.phase[None, :, None]).real
        x = np.empty((self.idx.size, z.shape[-1]))
        x[self.idx] = z
        return x


def responses(v):
    return v[..., [0, 2]].copy()  # membrane and signed upper-surface bending


def templates(A_static, B_static, layout, reference="dead"):
    if len(B_static) != 2 or len(A_static) != 2:
        raise ValueError("two static states only")
    stat = lambda x: x[1] - x[0] if reference == "dead" else x[1]
    ga = layout.harmonic(stat(responses(A_static)))
    gb = layout.harmonic(stat(responses(B_static)))
    return ga, gb


def predict(A_static, B_static, A_dynamic, layout, reference="dead"):
    """Only PT and G of B are arguments. A_dynamic is a total state."""
    ga, gb = templates(A_static, B_static, layout, reference)
    dg = gb - ga
    du = responses(A_dynamic) - responses(A_static[1])
    x = layout.harmonic(du)
    base = responses(B_static[1]) + du
    wt = np.asarray([1.0, 1.0 / 3.0])
    top = (wt * ga.conj() * x).sum(1)
    bottom = (wt * abs(ga) ** 2).sum(1)
    alpha = np.divide(top, bottom, out=np.zeros_like(top), where=bottom > 0.0)
    global_alpha = (layout.area @ top) / (layout.area @ bottom)
    # Direct per-component division is included as an ill-conditioning diagnostic.
    split = np.divide(x, ga, out=np.zeros_like(x), where=abs(ga) > 0.0)
    estimates = {
        "reuse": base,
        "scalar": base + layout.restore(split * dg),
        "pair": base + layout.restore(alpha[:, None] * dg),
        "projected": base + layout.restore(global_alpha * dg),
    }
    return estimates, dict(ga=ga, gb=gb, x=x, alpha=alpha, glob=global_alpha, bottom=bottom)


def evaluate(out):
    with np.load(INPUT / "sections9216.npz", allow_pickle=False) as z:
        names = ["F103844", "C31C70", "STEEL40", "CONC10", "GRADE400"]
        A = z["A100"]
        R = z["r"]
        area = z["area"]
        phi = z["angle"]
        region = z["zone"]
        candidates = {n: z[n] for n in names}
    result = []
    quality = []
    spatial = []
    controls = []
    whole = (A, R, area, phi, region, candidates)
    # A 10-degree registration is exact only on the overhang and the ramp.
    # The 12-sector and 36-sector restricted tests use identical reference areas.
    for n, scope in [(12, "plate"), (6, "plate"), (12, "changed"), (36, "changed")]:
        A, R, area, phi, region, candidates = whole
        selected = (region <= 1) if scope == "changed" else (region >= 0)
        indices = np.flatnonzero(selected)
        A = A[:, selected]
        R = R[selected]
        area = area[selected]
        phi = phi[selected]
        region = region[selected]
        candidates = {name: v[:, selected] for name, v in candidates.items()}
        pattern = RepeatedSectors(R, phi, area, region, n)
        for name, full in candidates.items():
            for m in range(2, 5):
                estimates, fit = predict(A[:2], full[:2], A[m], pattern)
                # Compare only after the predictions are complete.
                measured = responses(full[m])
                baseline = responses(A[m])
                for j, zname in enumerate(ZONES):
                    mask = region == j
                    wt = area[mask]
                    if not mask.any():
                        continue
                    iz = pattern.zone == j
                    wave = fit["x"]
                    gg = fit["ga"]
                    decay = pattern.restore(wave)
                    actual = responses(A[m]) - responses(A[1])
                    diff = responses(full[m]) - responses(full[1]) - actual

                    def energy(x, wt=wt, mask=mask):
                        return np.sum(wt * (x[mask, 0] ** 2 + x[mask, 1] ** 2 / 3.0))

                    share = 1.0 - energy(actual - decay) / energy(actual)
                    a0 = abs(fit["glob"])
                    quality.append(
                        dict(
                            sectors=n,
                            scope=scope,
                            case=name,
                            zone=zname,
                            stage=STAGES[m],
                            coordinate_residual_m=pattern.err,
                            min_ref_bending_MPa=np.min(abs(gg[iz, 1])),
                            min_ref_combined_MPa=np.sqrt(fit["bottom"][iz].min()),
                            max_modulus=np.max(abs(fit["alpha"][iz])),
                            global_modulus=a0,
                            global_phase_deg=np.degrees(np.angle(fit["glob"])),
                            projected_fraction=share,
                            energy_change_rms=np.sqrt(energy(diff) / wt.sum()),
                        )
                    )
                    for method, F in estimates.items():
                        for measure, r0, RB, hat in [
                            ("bending", baseline[:, 1], measured[:, 1], F[:, 1]),
                            ("membrane", baseline[:, 0], measured[:, 0], F[:, 0]),
                            ("upper", baseline.sum(1), measured.sum(1), F.sum(1)),
                            (
                                "lower",
                                baseline[:, 0] - baseline[:, 1],
                                measured[:, 0] - measured[:, 1],
                                F[:, 0] - F[:, 1],
                            ),
                        ]:
                            metrics = score(RB[mask], r0[mask], hat[mask], wt)
                            worst_i = np.flatnonzero(mask)[np.argmax(np.abs(RB[mask] - hat[mask]))]
                            result.append(
                                dict(
                                    sectors=n,
                                    scope=scope,
                                    case=name,
                                    zone=zname,
                                    stage=STAGES[m],
                                    method=method,
                                    measure=measure,
                                    worst_line=indices[worst_i],
                                    **metrics,
                                )
                            )
                    if name == "F103844" and n == 12 and scope == "plate":
                        for label, F in estimates.items():
                            ii = np.flatnonzero(mask)[np.argmax(abs(measured[mask, 1]))]
                            pick = np.flatnonzero(mask)[np.argmax(abs(F[mask, 1]))]
                            controls.append(
                                dict(
                                    zone=zname,
                                    stage=STAGES[m],
                                    method=label,
                                    real_line=ii,
                                    chosen_line=pick,
                                    real_max=abs(measured[ii, 1]),
                                    real_at_chosen=abs(measured[pick, 1]),
                                    predicted=abs(F[pick, 1]),
                                )
                            )
                if n == 12 and name == "F103844" and scope == "plate":
                    for ind in range(len(R)):
                        spatial.append(
                            dict(
                                line=ind,
                                stage=STAGES[m],
                                d_real=measured[ind, 1] - baseline[ind, 1],
                                **{k: obj[ind, 1] - baseline[ind, 1] for k, obj in estimates.items()},
                            )
                        )
    write_to(out, "cyclic_scores", result)
    write_to(out, "cyclic_quality", quality)
    write_to(out, "cyclic_change", spatial)
    write_to(out, "cyclic_locations", controls)
    print("tested", len(result), "comparisons")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--result-dir", type=Path, default=OUT)
    evaluate(p.parse_args().result_dir)
