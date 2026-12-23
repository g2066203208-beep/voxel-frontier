"""V13 研究记录差异检查。Python 3.9+，仅使用标准库。

在本文件所在目录运行 python -B resume.py。默认只读，退出码 0 表示跟踪范围内未变，
1 表示有差异，2 表示读取失败。--self-test 以内存副本做变化测试。--init 仅供首次建档，
不覆盖既有基线。后续如需登记已确认的修改，请把新基线另存为新版本，保留旧档和对应提交。
只比较列明的本地文件，不查远程新提交、未列文件、原始 ODB 或会议是否发生。
"""
from pathlib import Path
import argparse
import copy
import csv
import hashlib
import io
import json
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BASE = HERE / "baseline.json"
V = "paper/v13/"
STATUS = "ADVISOR_STATUS.md"
ITEMS = V + "ITEMS.csv"
SECTIONS = V + "SECTION_RESULTS.md"
PAPER = V + "manuscript-advisor-v31.json"
REF = "8108b5ca3c60cce5f3a04d37b2f368d5b9d2e5bf"

# 先匹配小节，未细分时沿用上级。末章、摘要与前置材料只提示对照改动原文。
COVER = {
    "1": "10 11 12 13 17", "1.3": "01 11", "1.4": "11 12 13 23",
    "2": "02 15 21", "2.5": "03 15 21", "2.5.2": "02 03 21",
    "3": "06 16 17", "3.5": "04 05 16 17", "3.6": "07 08 09 10 16",
    "3.6.4": "04 06 16", "3.6.5": "04 05 06 07 16", "3.6.6": "04 05 16",
    "4": "12 14 18", "4.3": "06 14", "4.4": "04 05 14", "4.5": "06 07 10 18",
    "4.6.1": "14 15", "4.6.2": "05 07", "4.6.3": "14", "4.6.4": "04 05",
    "4.6.5": "04 05 16", "4.6.6": "05 06 07", "4.6.7": "05 07 14 18",
    "4.6.8": "06 07", "4.6.9": "01 06 14 18",
    "5": "01 05 18 19 20", "5.1": "01 15 18", "5.2": "01 05 18",
    "5.3": "01 05 18", "5.4": "19 20", "5.4.6": "04 05 06 18 19 20",
    "5.5": "01 05 19", "6": "12 23", "front": "10 12 23"
}

def scopes(sec):
    while sec not in COVER and "." in sec:
        sec = sec.rsplit(".", 1)[0]
    return COVER.get(sec, "23")

def sha(data):
    return hashlib.sha256(data).hexdigest()

def stamp(value):
    return sha(json.dumps(value, sort_keys=True, ensure_ascii=False).encode())

def rows(md):
    for ln in md.splitlines():
        if re.match(r"^\|\s*\d", ln):
            yield [s.strip() for s in ln.split("|")[1:-1]]

def themes(md):
    out = {}
    for nr, ref, label, state, _ in rows(md):
        ranges = re.findall(r"A(\d+)(?:～A?(\d+))?", ref)
        if not ranges:
            raise ValueError("无法识别发言编号 " + ref)
        ledger = [f"A{i:02d}" for start,stop in ranges for i in range(int(start), int(stop or start) + 1)]
        out[nr] = dict(title=label, status=state, ledger=ledger)
    return out

def tracked():
    entries = {}
    def group(mode, topics, folder, files):
        for f in files.split():
            entries[folder+f] = (mode,topics)
    group("主题", "", "", STATUS)
    group("发言台账", "", V, "ITEMS.csv")
    group("章节索引", "", V, "SECTION_RESULTS.md")
    group("正文", "", V, "manuscript-advisor-v31.json")
    group("论文排版与导出", "02 10 12 21 23", V+"print/", "Thesis.docx Thesis.pdf pages.json source_to_print.json")
    group("材料一致性", "22 23", V, "review.json")
    group("组会材料", "21 22 23", V+"meeting/", "Progress.pdf Progress.pptx Script.md Brief.md")
    group("书面回复", "22 23", V+"meeting/", "Advisor-Reply.docx Advisor-Reply.pdf")
    group("模型依据", "02 03 15 21", "", "modal_review/README.md solve/README.md seismic/R4_modes.csv")
    group("研究条件", "04 05 07 16 17", "seismic/", "inputs.json screen.csv spectrum.csv sources.csv I7D_EQ07.csv I7R_EQ07.csv I7F_EQ07.csv")
    group("科研数据", "01 05 06 18 20", "rated/results/", "five_speed.csv peaks.csv transfer.csv checks.json change_pct.csv")
    group("科研数据", "01 04 05 20", "rated/results/", "100_intensity11.csv 120_intensity11.csv")
    group("科研数据", "01 06 14 18", "paper/fig/", "ring_profile.csv five_winds.csv")
    group("科研数据", "07 14", "paper/fig/", "phase13.csv")
    group("科研数据", "01 05 18 19 20", "paper/fig/", "j13_fields.csv")
    group("科研数据", "05 07 14 18 20", "height13/data/", "independent.json profile_peaks.csv profile_frames.csv profile_check.json window.csv window.json sync.csv")
    group("图件与原始记录", "01 18 19 20 21", "viewerR/", "plates_C11.json R100_C11.png R120_C11.png")
    group("计算归档清单", "05 14 20", "native/H120/", "dynamic.json history.json")
    for code in ("A","B"):
        group("科研数据", "01 04 05 06 18 20", "results"+code+"/", "peaks.csv checks.json 100_intensity.csv 120_intensity.csv")
    return entries

def build_units(path, raw, topics):
    parts = {}
    def put(key, scope, value):
        if key in parts:
            raise ValueError("重复编号 " + key)
        parts[key] = [scope, stamp(value)]
    if path == PAPER:
        for chapter in json.loads(raw)["chapters"]:
            sec = chapter["id"].lstrip("0")
            buckets = {}
            for b in chapter["blocks"]:
                if b["kind"] in ("h2","h3"):
                    sec = b["text"].split()[0]
                buckets.setdefault(sec, []).append(b)
            for label,values in buckets.items():
                put(label,scopes(label),values)
    elif path == ITEMS:
        for row in list(csv.reader(io.StringIO(raw.decode("utf-8-sig"))))[1:]:
            scope = " ".join(k for k,x in topics.items() if row[0] in x["ledger"])
            put(row[0],scope or "22",row)
    elif path in (STATUS, SECTIONS):
        for row in rows(raw.decode("utf-8-sig")):
            key = row[0].split()[0]
            put(key,key if path == STATUS else "23",row)
    return parts

def scan(old):
    out = {}
    for path,(mode,scope) in tracked().items():
        file = ROOT/path
        prev = old.get("files",{}).get(path,{})
        if not file.is_file():
            if not old:
                raise FileNotFoundError(path)
            out[path] = dict(category=mode,topics=scope,sha256=None)
            continue
        raw = file.read_bytes()
        digest = sha(raw)
        if prev.get("sha256") == digest:
            out[path] = prev
            continue
        entry = dict(category=mode,topics=scope,sha256=digest)
        if file.suffix in (".csv",".json",".md"):
            entry["text_sha256"] = sha(raw.replace(b"\r\n",b"\n"))
        if path in (STATUS, ITEMS, SECTIONS, PAPER):
            entry["parts"] = build_units(path, raw, old.get("themes",{}) or themes((ROOT/STATUS).read_text(encoding="utf-8-sig")))
        out[path] = entry
    return out

def compare(old, current):
    changed = []
    for path in sorted(set(current)|set(old)):
        a,b = old.get(path,{}),current.get(path,{})
        if a.get("sha256") == b.get("sha256"):
            continue
        mode = (b or a)["category"]
        scope = (b or a)["topics"]
        what = "仅比对改动处"
        if not b.get("sha256"):
            what = "本地文件缺失，请核实版本或下载状态"
        elif a.get("text_sha256") and a["text_sha256"] == b.get("text_sha256"):
            what,scope = "仅换行格式变化", ""
        elif "parts" in a and "parts" in b:
            u,w = a["parts"],b["parts"]
            diff = [k for k in sorted(set(u)|set(w)) if u.get(k)!=w.get(k)]
            affected = {s for k in diff for record in (u,w) for s in record.get(k,[""])[0].split()}
            scope = " ".join(sorted(affected))
            what = ("仅核对 "+ "、".join(diff)) if diff else "分项未变，仅核对顺序、元数据及格式"
        elif mode in ("论文排版与导出","组会材料","书面回复","材料一致性","章节索引"):
            what = "检查导出、页码及变动内容，不能仅凭文件变化认定数据变更"
        elif mode in ("研究条件","科研数据","计算归档清单","图件与原始记录"):
            what = "复核变动的工况、单位和对应图表，不自动启动求解"
        changed.append((mode,path,scope,what))
    return changed

def test(data):
    old = data["files"]
    assert not compare(old,old)
    for name, key, expected in ((STATUS,"03","03"),(ITEMS,"A38","20"),(ITEMS,"A44","23"),(ITEMS,"A45","23"),(PAPER,"4.6.9","01 06 14 18"),(SECTIONS,"3.7","23")):
        new = copy.deepcopy(old)
        new[name]["sha256"] = new[name]["text_sha256"] = "changed"
        new[name]["parts"][key][1] = "changed"
        diff = compare(old,new)
        assert len(diff)==1 and diff[0][2] == expected and key in diff[0][-1]
    new = copy.deepcopy(old)
    del new[V+"print/Thesis.pdf"]
    assert "缺失" in compare(old,new)[0][-1]
    new[STATUS]["sha256"] = "changed"
    assert any("换行" in d[-1] for d in compare(old,new))
    print("自测通过。未改写证据与基线。")

def run():
    parser = argparse.ArgumentParser(description=__doc__)
    g=parser.add_mutually_exclusive_group()
    g.add_argument("--init",action="store_true",help="一次性生成基线，拒绝覆盖旧档")
    g.add_argument("--self-test",action="store_true",help="在内存中模拟变更")
    args=parser.parse_args()
    if args.init:
        if BASE.exists():
            raise FileExistsError("基线已存在，不覆盖")
        data=dict(version="V31-R52-13",source_commit=REF,
                  scope="仅记录 new21 的现有证据，主题编号与 ADVISOR_STATUS.md 一致。科研输入、报告导出与会务状态分别判断。",
                  themes=themes((ROOT/STATUS).read_text(encoding="utf-8-sig")),files=scan({}))
        if len(data["themes"])!=23 or len(data["files"][ITEMS]["parts"])!=46 or len(data["files"][SECTIONS]["parts"])!=104:
            raise ValueError("主题、发言或章节索引数量不符")
        test(data)
        with BASE.open("x",encoding="utf-8",newline="\n")as f:
            json.dump(data,f,indent=2,ensure_ascii=False)
            f.write("\n")
        print("已建立基线，共",len(data["files"]),"份文件。")
        return 0
    data=json.loads(BASE.read_bytes())
    if args.self_test:
        test(data)
        return 0
    current = scan(data)
    delivered = ROOT / "defense15" / "baseline.json"
    if delivered.exists():
        edition = json.loads(delivered.read_bytes())
        for path in edition["retired"]:
            if path in data["files"] and not (ROOT/path).exists():
                assert path.startswith("paper/v13/meeting/")
                data["files"].pop(path)
                current.pop(path)
        if sha((ROOT/STATUS).read_bytes()) == edition["files"][STATUS]:
            data["files"].pop(STATUS)
            current.pop(STATUS)
        print("另按 defense15 核对本次材料、历史导航及撤稿清单。")
    diffs = compare(data["files"],current)
    if not diffs:
        print("已跟踪的",len(data["files"]),"份证据无变化。沿用现有记录，另核对新增资料与会务进展。")
        return 0
    for mode,path,scope,what in diffs:
        print(f"【{mode}】{path}  {what}"+(f"  关联主题 {scope}" if scope else ""))
    return 1

if __name__=="__main__":
    try:
        raise SystemExit(run())
    except (ValueError, OSError, KeyError, IndexError, csv.Error) as error:
        print("检查未完成。",error,file=sys.stderr)
        raise SystemExit(2)
