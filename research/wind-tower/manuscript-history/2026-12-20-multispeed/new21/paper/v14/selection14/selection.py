"""Compare global plate demand with section-based frame selection.

CPython 3.10+ standard library only. No ODB access or solver. With no options,
recompute and compare with the published files. --write refreshes derived files
in this directory only. The source CSVs are opened read-only.
"""
import argparse
import csv
import hashlib
import io
import json
import math
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]  # new21
RATED = "rated/results/"
LEVEL = 0.15483617069309716  # F11 / C11 earthquake scale, rated/README.md
FY = {100: 315., 120: 295.}  # nominal yield by stock thickness, MPa
SPEEDS = ("09", "11", "15", "19", "24")
CASES = [f"W{s}" for s in SPEEDS] + ["E07"] + [f"C{s}" for s in SPEEDS]
PHASE = [*range(249), 248.995]
MOMENTS = ("CT_Mx_MNm", "CT_Mz_MNm", "S_Mx_MNm", "S_Mz_MNm")
SOURCE, ERRORS = {}, defaultdict(float)
LIMITS = {
    "grid_s": 1e-5, "plate_MPa": 1e-6, "outer_MPa": 1e-6,
    "CT_minus_sum_C_T_MNm": 3e-8, "moments_MNm": 3e-8,
    "summary_ratio": 1e-8, "E07_mirror_MNm": 3e-8,
    "rated_split_MNm": 1e-9, "wind_seismic_component_MNm": 3e-6,
}


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def near(test, x, y):
    diff = abs(float(x) - float(y))
    require(diff <= LIMITS[test], f"{test}: {x} vs {y}")
    ERRORS[test] = max(ERRORS[test], diff)


def read(rel):
    raw = (ROOT / rel).read_bytes().replace(b"\r\n", b"\n")
    rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
    SOURCE[rel] = {"sha256_lf": hashlib.sha256(raw).hexdigest(), "data_rows": len(rows)}
    return rows


def index(rows, mm_col="mm"):
    result = {(int(r[mm_col]), r["case"]): r for r in rows}
    require(len(result) == len(rows), "duplicate summary key")
    return result


def series(rows, m, case):
    block = [r for r in rows if int(r.get("mm", m)) == m and r["case"] == case]
    # No interpolation. Drop 30 pre-event fields only for the untrimmed exports.
    if len(block) == 280 and case != "E07":
        for j, r in enumerate(block[:30]):
            near("grid_s", r["t_s"], j)
        block = block[30:]
    require(len(block) == len(PHASE), f"{m} {case} count={len(block)}")
    for r, tau in zip(block, PHASE, strict=True):
        near("grid_s", r["t_s"], tau + (0 if case == "E07" else 30))
        if "phase_s" in r:
            near("grid_s", r["phase_s"], tau)
    return block


@dataclass(frozen=True)
class Frame:
    t: float
    tau: float
    plate: float
    outer: float
    site: str
    outer_site: str
    mx: float
    mz: float
    sx: float
    sz: float
    plate_r: str
    outer_r: str

    @property
    def ct(self):
        return math.hypot(self.mx, self.mz)

    @property
    def steel(self):
        return math.hypot(self.sx, self.sz)

    @property
    def signed(self):
        return self.mx, self.mz, self.sx, self.sz


def align(m, case, sec, fld, prefix):
    result = []
    for r, f in zip(series(sec, m, case), series(fld, m, case), strict=True):
        near("plate_MPa", r["plate_MPa"], f["plate_MPa"])
        for name in ("Mx_MNm", "Mz_MNm"):
            combined = float(r[prefix+"C_"+name]) + float(r[prefix+"T_"+name])
            near("CT_minus_sum_C_T_MNm", r[prefix+"CT_"+name], combined)
        a = Frame(float(r["t_s"]), float(r["phase_s"]),
                  float(f["plate_MPa"]), float(f["outer_MPa"]),
                  f["plate_site"], f["outer_site"],
                  *(float(r[prefix+k]) for k in MOMENTS),
                  f.get("plate_r_m", ""), f.get("outer_r_m", ""))
        near("moments_MNm", a.ct, r[prefix+"CT_M_MNm"])
        near("moments_MNm", a.steel, r[prefix+"S_M_MNm"])
        require(a.plate >= a.outer >= 0 and a.site, f"invalid field for {m} {case}")
        if f.get("outer_r_m"):
            require(float(f["outer_r_m"]) >= 2.35, "invalid outer peak radius")
        result.append(a)
    return result


def compare_fields(m, case, field_rows, frames):
    for r, a in zip(series(field_rows, m, case), frames, strict=True):
        near("plate_MPa", a.plate, r["plate_MPa"])
        near("outer_MPa", a.outer, r["outer_MPa"])
        require((a.site, a.outer_site) == (r["plate_site"], r["outer_site"]),
                f"{m} {case} site mismatch at {a.t}")


def load():
    result = {}
    rated_sec = read(RATED+"sections.csv")
    rated_fld = read(RATED+"frames.csv")
    for m in FY:
        for group, cases in (("A", ["W09", "W19", "C09", "C19", "E07"]),
                             ("B", ["W15", "W24", "C15", "C24"])):
            suffix = "" if m == 100 else "120"
            sec = read(f"sections/{group}{suffix}_frames.csv")
            for case in cases:
                fld = read(f"results{group}/{m}_{case}_fields.csv")
                result[m, case] = align(m, case, sec, fld, "s")
        # E07 is counted once, including when repeated in different exports.
        e = result[m, "E07"]
        compare_fields(m, "E07", read(f"resultsB/{m}_E07_fields.csv"), e)
        compare_fields(m, "E07", rated_fld, e)
        for a, r in zip(e, series(rated_sec, m, "E07"), strict=True):
            for v, k in zip(a.signed, MOMENTS, strict=True):
                near("E07_mirror_MNm", v, r[k])
        result[m, "W11"] = align(m, "W11", rated_sec, rated_fld, "")
        native_c11 = read(f"{RATED}{m}_C11_frames.csv")
        result[m, "C11"] = align(m, "C11", rated_sec, native_c11, "")
        compare_fields(m, "C11", rated_fld, result[m, "C11"])
        # Separate signed moments only. The plate von Mises fields are not additive.
        for w, f, c in zip(result[m, "W11"], series(rated_sec, m, "F11"),
                           result[m, "C11"], strict=True):
            for wind, k, comb in zip(w.signed, MOMENTS, c.signed, strict=True):
                near("rated_split_MNm", wind, (float(f[k])-LEVEL*comb)/(1-LEVEL))
        # Reconstruct combined moments without duplicating the equilibrium state.
        for speed in SPEEDS:
            for wind, quake, comb in zip(result[m, "W"+speed], e,
                                         result[m, "C"+speed], strict=True):
                for w, q, c, initial in zip(wind.signed, quake.signed,
                                            comb.signed, e[0].signed, strict=True):
                    near("wind_seismic_component_MNm", c, w + (q-initial))
    return result


def controls(series_by_case):
    five = index(read(RATED+"five_speed.csv"))
    rated = index(read(RATED+"peaks.csv"))
    transfer = index(read(RATED+"transfer.csv"), "thickness_mm")
    out, refs, selected = [], {}, []
    for case in CASES:
        for mm, fy in FY.items():
            key = mm, case
            seq = series_by_case[key]
            f = max(seq, key=lambda x: x.plate)
            o = max(seq, key=lambda x: x.outer)
            ct = max(seq, key=lambda x: x.ct)
            s = max(seq, key=lambda x: x.steel)
            rank = sorted(seq, key=lambda x: (-x.ct, x.t))
            refs[key] = (f, o, ct, s, rank)
            data = rated[key] if case == "E07" else five[key]
            sect = transfer[key] if case == "E07" else data
            for attr, peak in (("plate", f), ("outer", o)):
                near(attr+"_MPa", getattr(peak, attr), data[attr+"_MPa"])
                near("grid_s", peak.t, data[attr+"_t_s"])
            for side, val, peak in (("CT", ct.ct, ct), ("S", s.steel, s)):
                near("moments_MNm", val, sect[side+"_M_max_MNm"])
                near("grid_s", peak.t, sect[side+"_M_t_s"])
            near("summary_ratio", f.plate/fy, data["plate_ratio"])
            require(f.site == data["plate_site"], "plate site mismatch")
            if case in ("E07", "C11", "W11"):
                require(float(rated[key]["nominal_MPa"]) == fy, "different stock class")
            gap = f.plate - ct.plate
            out.append(dict(case=case, mm=mm, source=data["source"],
                            nominal_MPa=fy, frames=len(seq),
                            plate_t_s=f.t, plate_site=f.site, plate_MPa=f.plate,
                            outer_t_s=o.t, outer_site=o.outer_site, outer_MPa=o.outer,
                            CT_t_s=ct.t, CT_peak_MNm=ct.ct,
                            S_t_s=s.t, S_peak_MNm=s.steel,
                            CT_at_plate_MNm=f.ct, S_at_plate_MNm=f.steel,
                            outer_at_plate_MPa=f.outer, plate_at_CT_MPa=ct.plate,
                            plate_at_S_MPa=s.plate, plate_at_outer_MPa=o.plate,
                            peak_ratio=f.plate/fy, CT_frame_ratio=ct.plate/fy,
                            CT_minus_plate_s=ct.t-f.t, CT_rank_of_plate=rank.index(f)+1,
                            missed_MPa=gap, missed_pct=100*gap/f.plate))
            for x in sorted({f, o, ct, s}, key=lambda frame: frame.t):
                selected.append(dict(case=case, mm=mm, t_s=x.t, phase_s=x.tau,
                    peak_of="+".join(name for name, y in (("plate", f), ("outer", o),
                                       ("CT", ct), ("S", s)) if x == y),
                    plate_MPa=x.plate, plate_site=x.site, outer_MPa=x.outer,
                    outer_site=x.outer_site, CT_Mx_MNm=x.mx, CT_Mz_MNm=x.mz,
                    CT_M_MNm=x.ct, S_Mx_MNm=x.sx, S_Mz_MNm=x.sz,
                    S_M_MNm=x.steel, CT_rank=rank.index(x)+1,
                    plate_r_m=x.plate_r or (rated[key]["plate_r_m"] if x == f else ""),
                    outer_r_m=x.outer_r))
    return refs, out, selected


def sign(v):
    return "increase" if v > 1e-12 else "decrease" if v < -1e-12 else "unchanged"


def compare(refs, case, method, n):
    chosen = {}
    for m in FY:
        f, o, ct, s, rank = refs[m, case]
        if method == "rank":
            candidates = rank[:n]
        elif method == "window":
            candidates = [x for x in rank if abs(x.t-ct.t) <= n]
        else:
            candidates = rank
        peak = max(candidates, key=lambda x: (x.plate, -x.t))
        chosen[m] = (peak, len(candidates), f)
    (a, na, pa), (b, nb, pb) = chosen.values()
    ra, rb = a.plate/FY[100], b.plate/FY[120]
    refdelta = pb.plate/FY[120] - pa.plate/FY[100]
    return dict(case=case, method=method, N=n if method == "rank" else "",
        half_window_s=n if method == "window" else "",
        count100=na, count120=nb, t100_s=a.t, t120_s=b.t,
        plate100_MPa=a.plate, plate120_MPa=b.plate,
        missed100_MPa=pa.plate-a.plate, missed120_MPa=pb.plate-b.plate,
        captured_both=int(a == pa and b == pb), drop_pct=100*(1-b.plate/a.plate),
        ratio100=ra, ratio120=rb, delta_ratio=rb-ra, direction=sign(rb-ra),
        full_delta_ratio=refdelta, full_direction=sign(refdelta),
        reversal=int((rb-ra)*refdelta < 0 and "unchanged" not in
                     (sign(rb-ra), sign(refdelta))))


def csv_bytes(rows):
    sio = io.StringIO(newline="")
    w = csv.DictWriter(sio, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    for r in rows:
        w.writerow({k: format(v, ".15g") if isinstance(v, float) else v
                    for k, v in r.items()})
    return sio.getvalue().encode("utf-8")


def report():
    frames = load()
    refs, peaks, selected = controls(frames)
    ranked, window, whole = [], [], []
    for case in CASES:
        whole.append(compare(refs, case, "all", None))
        ranked.extend(compare(refs, case, "rank", n) for n in (1, 2, 3, 4, 5, 10))
        window.extend(compare(refs, case, "window", t) for t in range(16))
    top = [r for r in ranked if r["N"] == 1]
    missed = [r["case"] for r in top if not r["captured_both"]]
    changed = [r["case"] for r in top if r["reversal"]]
    coincide = sum(p["outer_t_s"] == p["CT_t_s"] == p["S_t_s"] for p in peaks)
    require(set(ERRORS) == set(LIMITS), "an audit test was skipped")
    require(len(peaks) == 22 and coincide == 22, "recheck peak timing")
    require(missed == ["E07", "C09", "C24"] and changed == ["C24"],
            "selection result differs from the published sample")
    require(all(r["captured_both"] for r in ranked if r["N"] >= 5),
            "unexpected top-five result")
    require(all(r["captured_both"] for r in window if r["half_window_s"] >= 13),
            "unexpected time window result")
    checks = dict(input_csv=SOURCE, script_sha256_lf=hashlib.sha256(
                  Path(__file__).read_bytes().replace(b"\r\n", b"\n")).hexdigest(),
                  case_count=len(CASES), geometries_mm=list(FY),
                  nominal_strength_MPa=FY, total_frame_rows=sum(map(len, frames.values())),
                  outer_CT_S_coincident=coincide, top_one_missed=missed,
                  top_one_ratio_reversal=changed, max_abs_errors=dict(ERRORS),
                  numerical_check_limits=LIMITS)
    return {"controls.csv": csv_bytes(peaks), "events.csv": csv_bytes(selected),
            "pairs.csv": csv_bytes(whole+top), "rank.csv": csv_bytes(ranked),
            "window.csv": csv_bytes(window),
            "verification.json": (json.dumps(checks, indent=2, sort_keys=True)+"\n").encode()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="regenerate derived files")
    cfg = parser.parse_args()
    for name, data in report().items():
        dest = OUT / name
        if cfg.write:
            dest.write_bytes(data)
        else:
            require(dest.read_bytes().replace(b"\r\n", b"\n") == data, f"diff: {name}")
        print("wrote" if cfg.write else "verified", name)
