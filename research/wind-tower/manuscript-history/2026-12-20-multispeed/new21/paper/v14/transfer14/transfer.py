"""Rebuild the Chapter 5 paired checks from previously exported fields. Python 3.9+."""
from collections import defaultdict
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import csv
import io
import json
import math

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[2]  # new21
CASES = "W09 W11 W15 W19 W24 E07 C09 C11 C15 C19 C24 F11".split()
MM = (100, 120)
PLATE, OUTER, STEEL, HIGH, LOW, UP, DOWN = (
    "plate_MPa", "outer_MPa", "s01_vm_MPa", "c31_Smax_MPa", "c31_Smin_MPa",
    "pt_dS11_max_MPa", "pt_dS11_min_MPa")
CT, ST = "CT_M_MNm", "S_M_MNm"
FIELDS = (PLATE, OUTER, STEEL, HIGH, LOW, UP, DOWN, CT, ST)
WIND_ONLY = (PLATE, OUTER, CT, ST)   # W11 has no matched adjacent stress profile
DIGESTS = {}
CHECKS = defaultdict(lambda: dict(count=0, max_abs_error=0.0))


def require(ok, *context):
    if not ok:
        raise ValueError(context)


def check(name, x, y, tolerance=1.e-6):
    err = abs(float(x) - float(y))
    require(err <= tolerance, name, x, y, err)
    d = CHECKS[name]
    d["count"] += 1
    d["tolerance"] = tolerance
    d["max_abs_error"] = max(d["max_abs_error"], err)


@lru_cache(None)
def read(path):
    raw = (BASE / path).read_bytes()
    data = list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
    DIGESTS[path] = dict(file=path, rows=len(data), bytes=len(raw), sha256=sha256(raw).hexdigest())
    return data


def subset(path, **filters):
    return [r for r in read(path) if all(r[k] == str(v) for k, v in filters.items())]


def one(path, **filters):
    row, = subset(path, **filters)
    return row


def write_table(name, rows):
    with (HERE / name).open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def tensor(r):
    return [float(r["S" + k]) for k in ("11", "22", "33", "12", "13", "23")]


def principal(r):
    """Symmetric 3x3 eigenvalues from the deviatoric invariants, independent of eigvalsh."""
    a, b, c, d, e, f = tensor(r)
    q = (a + b + c) / 3
    x, y, z = a-q, b-q, c-q
    p = math.sqrt((x*x + y*y + z*z + 2*(d*d + e*e + f*f)) / 6)
    if p == 0:
        return {"max": q, "min": q}
    det = x*y*z + 2*d*e*f - x*f*f - y*e*e - z*d*d
    phi = math.acos(max(-1., min(1., det / (2*p**3)))) / 3
    return {"max": q + 2*p*math.cos(phi), "min": q + 2*p*math.cos(phi + 2*math.pi/3)}


def vm(r):
    a, b, c, d, e, f = tensor(r)
    return math.sqrt(((a-b)**2 + (b-c)**2 + (c-a)**2)/2 + 3*(d*d + e*e + f*f))


def sources(case, mm):
    if case.endswith("11"):
        parent = "rated/results"
        name = "wind_check" if case == "W11" else f"{case}_frames"
        return parent, f"{parent}/{mm}_{name}.csv", f"{parent}/sections.csv", f"{parent}/transfer.csv"
    tag = "B" if case[-2:] in ("15", "24") else "A"
    series = tag + ("120" if mm == 120 else "")
    parent = "results" + tag
    return parent, f"{parent}/{mm}_{case}_fields.csv", f"sections/{series}_frames.csv", f"sections/{tag}_transfer.csv"


def normalized_series(case, mm):
    parent, fields, sections, _ = sources(case, mm)
    prefix = "s" if parent.startswith("results") else ""
    axes = subset(sections, case=case, **({} if prefix else {"mm": mm}))
    w11 = case == "W11"
    start = 0 if case == "E07" else 30
    raw = read(fields)
    require(len(raw) == 250 + (0 if w11 else start), mm, case, fields, len(raw))
    if case == "E07":
        require(raw == read(f"resultsB/{mm}_E07_fields.csv"), "E07 repeat differs", mm)
    history = raw if w11 else raw[start:]
    require(len(history) == len(axes) == 250, mm, case, "invalid window")
    actual = subset("height13/data/independent.csv", case=case) if w11 and mm == 120 else None
    if actual is not None:
        require(len(actual) == 250, "independent W11 window")
    frames = []
    for i, (r, s) in enumerate(zip(history, axes)):
        phase = float(i) if i < 249 else 248.995
        t = start + phase
        check("step_clock_s", r["t_s"], t, 1.e-5)
        check("section_clock_s", s["t_s"], t)
        check("phase_s", s["phase_s"], phase)
        row = dict(t_s=t, phase_s=phase)
        if w11:
            row.update(plate_MPa=float(r["wind_MPa"]), outer_MPa=float(r["wind_outer_MPa"]),
                       plate_site=r["wind_ip"])
            check("W11_tensor_vm_MPa", vm(r), row[PLATE])
            if actual is not None:
                h = actual[i]
                check("H120_clock_s", h["step_s"], t, 1.e-5)
                for name in (PLATE, OUTER):
                    check("W11_H120_" + name, row[name], h[name], 1.e-5)
        else:
            require(r["case"] == case and int(r["frame"]) == round(200*t), case, mm, t)
            for name in FIELDS[:-2] + ("plate_r_m", "outer_r_m", "anchor_MPa"):
                row[name] = float(r[name])
                require(math.isfinite(row[name]), case, mm, t, name)
            for name in ("plate_site", "outer_site"):
                row[name] = r[name]
            require(row["outer_r_m"] >= 2.35 and row[PLATE] >= row["anchor_MPa"], mm, case, t)
            require(row[DOWN] <= row[UP] and row[LOW] <= row[HIGH], mm, case, t)
        require(row[PLATE] >= row[OUTER] >= 0, mm, case, t)
        check("flange_in_section_file_MPa", s["plate_MPa"], row[PLATE])
        # Recombine signed bending components about the common centre, before taking norms.
        def vector(parts):
            return tuple(sum(float(s[f"{prefix}{part}_M{a}_MNm"]) for part in parts) for a in ("x", "z"))
        for comp, ref in zip(vector(("C", "T")), vector(("CT",))):
            check("CT_component_MNm", comp, ref)
        for name, parts in [(CT, ("C", "T")), (ST, ("S",))]:
            row[name] = math.hypot(*vector(parts))
            check("bending_norm_MNm", row[name], s[prefix+name])
        frames.append(row)
    return frames


def get_peaks(case, mm, series):
    parent, _, _, transfer = sources(case, mm)
    peak = one(parent + "/peaks.csv", case=case, mm=mm)
    summary = one(transfer, case=case, thickness_mm=mm)
    names = WIND_ONLY if case == "W11" else FIELDS
    out = {}
    for name in names:
        choose = min if name in (LOW, DOWN) else max
        frame = choose(series, key=lambda r: r[name])
        out[name] = frame
        if name in (CT, ST):
            side = name.split("_")[0]
            check("moment_envelope_MNm", frame[name], summary[side+"_M_max_MNm"])
            check("moment_envelope_s", frame["t_s"], summary[side+"_M_t_s"])
        elif name in peak:
            check("stress_envelope_MPa", frame[name], peak[name])
        if name in (PLATE, OUTER):
            region = name.split("_")[0]
            check("flange_envelope_s", frame["t_s"], peak[region+"_t_s"])
            site = region + "_site"
            if site in frame:
                require(frame[site] == peak[site], mm, case, name, site)
        if name in (HIGH, LOW) and parent.startswith("results"):
            kind = "max" if name == HIGH else "min"
            item = one(parent+"/crown.csv", case=case, mm=mm, principal=kind)
            check("principal_tensor_MPa", principal(item)[kind], frame[name])
            check("principal_time_s", item["t_s"], frame["t_s"])
        if name == PLATE:
            check("plate_ratio", frame[name] / (315 if mm == 100 else 295), peak["plate_ratio"])
            if case != "W11":
                require(1.70 <= frame["plate_r_m"] <= 1.80, "whole peak outside anchorage band")
                check("peak_in_inner_band_MPa", frame["anchor_MPa"], frame[name])
            check("CT_at_plate_MNm", frame[CT], summary["CT_M_at_plate_MNm"])
            check("S_at_plate_MNm", frame[ST], summary["S_M_at_plate_MNm"])
    if case == "W11":
        require(all(peak[k] == "" for k in (HIGH, LOW, STEEL, UP)), "check new W11 evidence")
    return out


def paired(case):
    seq = [normalized_series(case, m) for m in MM]
    pair = [get_peaks(case, m, r) for m, r in zip(MM, seq)]
    envelopes, events = [], []
    checks = one(sources(case, 100)[0]+"/change_pct.csv", case=case)
    base = dict(case=case, origin="signed_separation" if case == "W11" else "independent_step")
    marks = defaultdict(list)
    for name in FIELDS:
        row = dict(**base, measure=name, statistic="min" if name in (LOW, DOWN) else "max",
                   v100=None, v120=None, t100_s=None, t120_s=None, delta=None, change_magnitude_pct=None)
        if name in pair[0]:
            x, y = (r[name] for r in pair)
            a, b = x[name], y[name]
            row.update(v100=a, v120=b, t100_s=x["t_s"], t120_s=y["t_s"], delta=b-a,
                       change_magnitude_pct=100*(abs(b)/abs(a)-1) if a else None)
            if name in checks:
                check("relative_peak_change_pct", row["change_magnitude_pct"], checks[name])
            for mm, t in zip(MM, (x["t_s"], y["t_s"])):
                marks[t].append(f"{mm}:{name}")
        envelopes.append(row)
    for x, y in zip(*seq):
        require(x["t_s"] == y["t_s"], case, "misaligned frames")
        t = x["t_s"]
        if t not in marks:
            continue
        r = dict(**base, t_s=t, phase_s=x["phase_s"], controls="|".join(marks[t]))
        for key in FIELDS + ("anchor_MPa", "plate_site", "plate_r_m", "outer_site", "outer_r_m"):
            r[key+"_100"] = x.get(key)
            r[key+"_120"] = y.get(key)
        for key in FIELDS:
            r[key+"_delta"] = y[key]-x[key] if key in x else None
        events.append(r)
    return envelopes, events, pair


def collect():
    env, sync, peaks = [], [], {}
    for case in CASES:
        a, b, peaks[case] = paired(case)
        env.extend(a)
        sync.extend(b)
    return env, sync, peaks



def report(env, peaks):
    available = [c for c in CASES if c != "W11"]
    for case in available:
        for x in peaks[case]:
            require(len({x[k]["t_s"] for k in (OUTER, STEEL, HIGH, CT, ST)}) == 1,
                    case, "review timing statement")
    late = {c for c in available if peaks[c][0][OUTER]["t_s"] != peaks[c][0][PLATE]["t_s"]}
    require(late == {"E07", "C09", "C24"}, "review lag cases", late)
    require(all(r["t100_s"] == r["t120_s"] for r in env), "review paired clocks")

    def changes(fields):
        return [r["change_magnitude_pct"] for r in env
                if r["case"] in available and r["measure"] in fields]

    def span(field, sign=1):
        a = [sign*v for v in changes([field])]
        require(min(a)>0, field, "review trend")
        return f"{min(a):.2f}%～{max(a):.2f}%"

    def values(c, trigger, field):
        return "→".join(f"{x[trigger][field]:.3f}" for x in peaks[c])

    def time(c, field):
        return f"{peaks[c][0][field]['t_s']:g}"

    def miss(c):
        return "、".join(f"{x[PLATE][PLATE]-x[OUTER][PLATE]:.3f}" for x in peaks[c])

    lags = "、".join(f"{peaks[c][0][OUTER]['t_s'] - peaks[c][0][PLATE]['t_s']:g}"
                      for c in ("E07", "C09", "C24"))
    pt = changes([UP])
    m = max(map(abs, changes([CT, ST])))
    lines = [
        "# 内环加厚后钢混结合部的应力重分布与控制时刻",
        "",
        "## 构件间的响应差异",
        "",
        "在相邻构件应力齐全的 11 组配对工况中，内环由 100 mm 加厚至 120 mm 后，"
        f"法兰全区等效应力峰值降低 {span(PLATE,-1)}，外缘峰值升高 {span(OUTER)}。"
        f"钢塔底节等效应力峰值降低 {span(STEEL,-1)}，混凝土顶节最大主应力降低 {span(HIGH,-1)}，"
        f"最小主应力的绝对值降低 {span(LOW,-1)}。筋束轴向应力正增量峰值的变化范围为 "
        f"{min(pt):+.3f}%～{max(pt):+.3f}%，结合部两侧合弯矩峰值相对变化的绝对值最大为 {m:.2f}%。"
        "法兰外缘与相邻钢塔底节的应力变化方向相反，说明评价局部加厚效果时应区分板内应力重分布与截面传力需求。",
        "",
        "两种构造中，法兰外缘、钢塔底节、混凝土顶节最大主应力及两侧合弯矩的峰值均出现在各工况的同一保存帧。"
        f"其中 E07、C09、C24 的上述峰值分别较法兰全区峰值晚 {lags} s。"
        "下表各列均取同一时刻各自区域的极值。箭头左、右分别为原构造和 IR120，应力单位为 MPa。",
        "",
        "|工况|步时间 / s|全法兰|外缘|钢塔底节|混凝土最大主应力|混凝土最小主应力|筋束最大轴向应力增量|",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for case in ("W09", "E07", "C09", "C11", "C24"):
        for clock in ((PLATE, OUTER) if case in late else (PLATE,)):
            vals = [values(case, clock, key) for key in (PLATE, OUTER, STEEL, HIGH, LOW, UP)]
            lines.append("|"+"|".join([case, time(case, clock), *vals])+"|")
    a, b = (x[OUTER] for x in peaks["C24"])
    lines.extend([
        "",
        "若只截取外缘达峰的保存帧，原构造和 IR120 的全法兰等效应力峰值将分别低估 "
        f"{miss('E07')} MPa（E07），{miss('C09')} MPa（C09）及 {miss('C24')} MPa（C24）。"
        f"C24 中，混凝土顶节最小主应力出现在 {time('C24',LOW)} s，筋束最大正增量出现在 {time('C24',UP)} s。"
        f"法兰全区于 {time('C24',PLATE)} s 达峰，两个控制点的半径均约为 1.728 m。"
        f"至 {time('C24',OUTER)} s，原构造该帧全区最大值位于半径 {a['plate_r_m']:.3f} m 处"
        f"（{a['plate_site']}），IR120 位于半径 {b['plate_r_m']:.3f} m 处（{b['plate_site']}）。"
        "各区同帧极值可以对应不同积分点，不能拼合为单一材料点的应力状态。",
        "",
        "## 取值方法与适用范围",
        "",
        "- W09、W15、W19、W24 为单风。E07 为 EQ07 单震。C09、C11、C15、C19、C24 为五档风与 EQ07 的组合，"
        "二者采用 7 度罕遇研究情景。F11 为额定风与 7 度多遇研究情景组合。相同地震记录不构成多条独立样本。",
        "- W11 按额定风两级组合分离有符号分量，仅列两构造均可查的法兰和截面弯矩。"
        "钢塔、混凝土和筋束应力留空，不取 F11 替代。H120 单独核对额定单风法兰。"
        "D11 仅 IR120 有独立步。其他调幅重建情景缺少配对相邻应力场，未列入 11 组统计。",
        "- E07 取地震步 0～248.995 s，单风和组合取风时程 30～278.995 s，每组取整秒场及末帧共 250 帧。"
        "组合用风时程减 30 s 得起震后时间。单风同样减 30 s 仅为对时。输出间隔限制了峰时分辨率。",
        "- 法兰和钢塔采用初态与扰动张量相加后的等效应力。内侧锚固带为 1.70～1.80 m，外缘半径不小于 2.35 m。"
        "混凝土列总主应力，筋束列轴向应力增量的正、负极值。负增量表示相对平衡态的卸载。"
        "线性模态动力下的需求量不能判定开裂、塑性演化或承载能力。",
        "",
        "## 数据与复现",
        "",
        "- [各自包络](envelope.csv)列两构造各项极值及步时间。差值为改后减原值，变化率为两者绝对值之比减 1 后折算为百分数。"
        "对最小主应力及筋束最小增量均保留原负号。CT、S 分别为混凝土含筋束侧和钢塔侧的合弯矩，单位 MN·m。",
        "- [同刻对照](events.csv)按两构造全部控制时刻的并集列值。controls 标记达到包络的构造和指标。"
        "法兰单元号及积分点仅在源表提供时列出。[原始 CSV 指纹](sources.csv)的路径相对 new21。",
        "- [核查记录](checks.json)含原提取峰值对照、六分量主应力解析解、额定单风六分量等效应力、弯矩有符号分量重组和 H120 逐帧核查。"
        "解析复核沿用原有限元结果，无新增求解或试验。用 Python 3.9 及以上版本运行 "
        "\x60python -B transfer.py\x60，仅在本目录生成结果。",
    ])
    return "\n".join(lines)+"\n"


def main():
    env, sync, peaks = collect()
    note = report(env, peaks)
    summary = dict(cases=CASES, adjacent_stress_pairs=len(CASES)-1, windows=2*len(CASES),
                   frames_each=250, sources=len(DIGESTS), envelope_rows=len(env),
                   event_rows=len(sync), comparisons=CHECKS)
    write_table("envelope.csv", env)
    write_table("events.csv", sync)
    write_table("sources.csv", [DIGESTS[k] for k in sorted(DIGESTS)])
    (HERE/"checks.json").write_bytes((json.dumps(summary, indent=2, sort_keys=True)+"\n").encode())
    (HERE/"README.md").write_bytes(note.encode())
    print(f"Checked {len(DIGESTS)} CSV sources, {len(env)} envelope rows, {len(sync)} events.")


if __name__ == "__main__":
    main()
