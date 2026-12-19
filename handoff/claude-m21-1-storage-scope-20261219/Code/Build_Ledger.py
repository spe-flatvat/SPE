#!/usr/bin/env python3
"""M21-1 台帳生成（Claude作成。静的解析と固定コミットの実バイト読取のみ。新規計算なし）。
入力: --repo 固定コミットを含むlocal clone、--commits 固定SHA設定。出力: Results/*.csv。
"""
import argparse, ast, csv, hashlib, json, os, re, subprocess, sys, io
from collections import defaultdict, Counter

GIT = "/usr/bin/git"
FIX = dict(
    main="792e9d9012a844f50e1433d29ca0393c601a700f",
    request="f72b5eb30000aa61bf8fc645a034079d96ae8a6f",
    b1212="2812582f56f0e9e2cf564cf3c00732934c14c6db",
    b1214="4305016a334931046fbdf53a4e77c7fc1b417581",
    b1215="ec8f9ded4cea3bf70c820c26efc098bdb487d4b6",
    b1216="548623a1661add542f991f569b8e2e7f4aa84a49",
    chk1212="868306a02d299aaca9d8df6a6482e31e8b11302a",
    b114="3357cf16337a575635fbfd8dbcb4204b20fb874e",
    b105="e841d10f4fe7cec66b3bd996be29101a9c3ab445",
)
DIRS = dict(
    b1212="handoff/rp024-b12-12-integrated-full-series-20261219",
    b1214="handoff/rp024-b12-14-crisis-financing-integration-20261219",
    b1215="handoff/claude-rp024-b12-15-crisis-financing-independent-check-20261219",
    b1216="handoff/claude-rp024-b12-16-fiscal-cap-discontinuity-20261219",
    chk1212="handoff/claude-rp024-b12-12-independent-check-20261219",
    b114="handoff/rp024-b11-4-integrated-full-series-20261218",
)
ENGINE_FILES = ["Run.py", "Allocation.py", "Fetch.py", "Analyze.py", "Integrate.py", "UI.py", "git", "Manifest.csv", "Fixed_Inputs.json"]
REPO = None


def g(*a, inp=None):
    p = subprocess.run([GIT, *a], cwd=REPO, capture_output=True, input=inp)
    return p


def blob(c, p):
    q = g("cat-file", "blob", f"{c}:{p}")
    return q.stdout if q.returncode == 0 else None


def tree(c, d):
    q = g("ls-tree", "-r", "--name-only", c, d + "/")
    return [x for x in q.stdout.decode().split("\n") if x]


def sha(d):
    return hashlib.sha256(d).hexdigest()


def main():
    global REPO
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    REPO = a.repo
    out = a.out
    for k, c in FIX.items():
        assert g("cat-file", "-e", c + "^{commit}").returncode == 0, ("missing commit", k, c)
    inv = {}   # (commit,path) -> dict
    edges = []
    exp_sha = {}   # (commit,path)->(bytes,sha,origin)

    def row(cat, c, p, origin_hash=None, use="", dependents=None, prior="", note=""):
        key = (c, p)
        d = blob(c, p)
        r = inv.setdefault(key, dict(category=cat, commit=c, path=p, cats=[cat], dependents=set(), use=use, prior=prior, note=note, origin=set()))
        if cat not in r["cats"]:
            r["cats"].append(cat)
        if dependents:
            r["dependents"].update(dependents)
        if origin_hash:
            r["origin"].add(origin_hash[2])
            exp_sha.setdefault(key, set()).add((origin_hash[0], origin_hash[1]))
        r["actual"] = None if d is None else (len(d), sha(d))
        return r

    # --- 1. 固定成果物（納品原本）
    deliv = [("b1212", "DELIV_B12-12", "B12-12 政策準拠OFF 36系列1,080年次の統合成果", "Claude B12-12独立検算 868306a0（同版、CUSTODY PASS）"),
             ("b1214", "DELIV_B12-14", "B12-14 診断ON（危機27系列810年次実計算＋平時9系列270年次再利用）", "Claude B12-15 ec8f9ded（同版の独立検算46件 PASS36/INFO10/FAIL0、ON再現27系列810年次）"),
             ("b1215", "DELIV_CLAUDE_B12-15", "B12-14の独立検算（Claude）", "納品時の取得後照合 CUSTODY PASS"),
             ("b1216", "DELIV_CLAUDE_B12-16", "中央普通発行枠の段差・財政回復判定の限定構造診断（Claude）", "納品時の取得後照合 CUSTODY PASS"),
             ("chk1212", "DELIV_CLAUDE_B12-12CHK", "B12-12の独立検算（Claude）", "納品時の取得後照合 CUSTODY PASS")]
    for k, cat, use, prior in deliv:
        for p in tree(FIX[k], DIRS[k]):
            row(cat, FIX[k], p, use=use, prior=prior)
    # --- 2. 実行時記録された固定依存（Dependencies.json / Source_Receipts.csv）
    for k in ("b1212", "b1214"):
        c, d = FIX[k], DIRS[k]
        for p in tree(c, d):
            name = p.rsplit("/", 1)[-1]
            if name.endswith("_Dependencies.json"):
                for pp, v in json.loads(blob(c, p)).items():
                    row("DEP_RUNTIME", v["commit"], pp, (v["bytes"], v["sha256"], f"{k}:{name}"), use="ネイティブ実行時に実際に読まれた固定依存（実行時記録）", dependents={f"{k}:{name}"})
        rb = blob(c, d + "/Source_Receipts.csv")
        for r in csv.DictReader(io.StringIO(rb.decode())):
            row("DEP_RECEIPT", r["commit"], r["path"], (int(r["bytes"]), r["sha256"], f"{k}:Source_Receipts.csv"), use="分析・UI段が入力として受領した固定原本", dependents={f"{k}:Source_Receipts.csv"})
    # --- 3. エンジン（B11-4固定ランナー）と Fetch.py のpin展開
    for n in ENGINE_FILES:
        row("ENGINE_B11-4", FIX["b114"], f"{DIRS['b114']}/{n}", use="固定ネイティブエンジン（--engine）。Run.py/Allocation.py/Fetch.py/git/Analyze.py はManifest.csvで照合", dependents={"b1212:Run_Full.py", "b1214:Run_Financing.py"})
    # エンジン静的参照（engine Run.py/Integrate.py/Analyze.py 内のPIN定数＋fetch(...)文字列から抽出）
    for cmt, pth, why in (
        ("a590a95ce94869bcc0b5464014f6e32b1f08e4df", "handoff/rp024-b11-2-capital-sensitivity-20261217/Cases.json", "engine Run.configure() が実行時に取得（B11-2 Cases.json）"),
        ("a590a95ce94869bcc0b5464014f6e32b1f08e4df", "handoff/rp024-b11-2-capital-sensitivity-20261217/Manifest.csv", "engine Integrate.checked() が固定ブロック照合に使用（到達は未確認）"),
        ("8e3ac9bd030403e68df8d290a34cbf175df55be1", "handoff/rp024-b11-3-capital-reproduction-20261217/Manifest.csv", "engine Integrate.checked() が固定ブロック照合に使用（到達は未確認）"),
        ("5fa8272deacc7adc14b9229e66a8e55cc3ec73d5", "handoff/chatgpt-capital-recovery-addon-20261207/Parameters.json", "engine Analyze.run() が固定取得（資本復旧パラメータ）")):
        row("ENGINE_STATIC_FETCH", cmt, pth, use=why, dependents={"b114:Run.py/Integrate.py/Analyze.py(静的参照)"})
    fetch_src = blob(FIX["b114"], f"{DIRS['b114']}/Fetch.py").decode()
    pins = dict(re.findall(r'"(\w+)":\s*\("([0-9a-f]{40})"', fetch_src))
    folders = dict(re.findall(r'"(\w+)":\s*\("[0-9a-f]{40}",\s*"([^"]+)"', fetch_src))
    sets = {"b105": ["Run.py", "Manifest.csv", "Policy_VAT_Trace.csv", "Native_Dependencies.json"],
            "b104": ["Run.py", "Finance.py", "Settings.json"],
            "b103": ["Run.py", "Settings.json", "Transmission.py", "Income.py", "Patch.py", "Capacity.py", "Price.py", "Resilience.py", "Growth.py", "SQ_Core_Reference.csv"],
            "b111": ["Calibration_Candidates.json", "Report.md"], "audit": ["Report.md"]}
    ROUTES = ("C_NEGATIVE_M05", "A_NEGATIVE_M05", "C_BASE_1PCT")
    sets["b105"] += [f"{k}_{r}_{m}.csv" for r in ROUTES for k, m in (("Annual", "OFF"), ("Capital", "OFF"), ("Recovery", "OFF"), ("Fiscal", "OFF"), ("Annual", "B9"))]
    for key, names in sets.items():
        for nm in names:
            row("DEP_FETCH_PIN", pins[key], f"handoff/{folders[key]}/{nm}", use=f"Fetch.py PINS[{key}] が実行前に固定取得するファイル", dependents={"b114:Fetch.py"})
    nd = json.loads(blob(pins["b105"], f"handoff/{folders['b105']}/Native_Dependencies.json"))
    nroutes = 0
    for route, d in nd.items():
        if route.endswith("_OFF"):
            nroutes += 1
            for pp, v in d.items():
                row("DEP_FETCH_B10-5_OFF", v["commit"], pp, (v["bytes"], v["sha256"], f"b105:Native_Dependencies.json:{route}"), use="Fetch.py prepare() がB10-5 OFF経路の実行時記録から展開する固定依存（M20連鎖を含む）", dependents={"b114:Fetch.py"})
    # --- 4. main既存（M20固定基準）— 参照のみ
    for p in tree(FIX["main"], "engine/baselines/f-sq-n3-20261130"):
        row("MAIN_EXISTING_M20", FIX["main"], p, use="main既存のM20固定基準。上書き禁止", note="main固定SHA")
    # --- 5. 行の整理
    ids = {}
    rows = []
    cat_order = ["DELIV_B12-12", "DELIV_B12-14", "ENGINE_B11-4", "ENGINE_STATIC_FETCH", "DEP_RUNTIME", "DEP_RECEIPT", "DEP_FETCH_PIN", "DEP_FETCH_B10-5_OFF", "DELIV_CLAUDE_B12-12CHK", "DELIV_CLAUDE_B12-15", "DELIV_CLAUDE_B12-16", "MAIN_EXISTING_M20"]
    for r in inv.values():
        r["category"] = sorted(r["cats"], key=lambda x: cat_order.index(x))[0]
    ordered = sorted(inv.values(), key=lambda r: (cat_order.index(r["category"]), r["commit"], r["path"]))
    return ordered, exp_sha, out, pins, folders, nroutes


def finish(ordered, exp_sha, out, pins, folders, nroutes):
    # ---- 期待ハッシュ: (a) 依存台帳 (b) 納品フォルダ自身のManifest.csv
    manifest_exp = {}
    for k, d in DIRS.items():
        mb = blob(FIX[k], d + "/Manifest.csv")
        if mb:
            for r in csv.DictReader(io.StringIO(mb.decode())):
                manifest_exp[(FIX[k], d + "/" + r["path"])] = (int(r["bytes"]), r["sha256"])
    # main既存M20台帳との重複
    m20 = json.loads(blob(FIX["main"], "engine/baselines/f-sq-n3-20261130/evidence/Dependencies.json"))
    m20set = {(x["commit"], x["path"]): (x["size"], x["sha256"]) for x in m20}
    main_tree = set(g("ls-tree", "-r", "--name-only", FIX["main"]).stdout.decode().split("\n"))
    commits = sorted({r["commit"] for r in ordered})
    inv_rows = []
    problems = []
    for i, r in enumerate(ordered, 1):
        key = (r["commit"], r["path"])
        act = r["actual"]
        exps = set(exp_sha.get(key, set()))
        if key in manifest_exp:
            exps.add(manifest_exp[key])
        if act is None:
            state, esha, ebytes = "UNRETRIEVABLE", "", ""
            problems.append(key)
        else:
            if exps:
                ok = all(e[0] == act[0] and e[1] == act[1] for e in exps)
                state = "VERIFIED_AGAINST_LEDGER" if ok else "MISMATCH"
                if not ok:
                    problems.append(key)
            else:
                state = "RETRIEVED_BYTES_RECORDED"
        sha_col, size_col = (act[1], act[0]) if act else ("", "")
        origin = sorted(r["origin"]) + (["Manifest.csv(納品フォルダ)"] if key in manifest_exp else [])
        cat = r["category"]
        p = r["path"]
        name = p.rsplit("/", 1)[-1]
        ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
        overlap = key in m20set
        # ---- 収納区分と候補
        if cat == "MAIN_EXISTING_M20":
            cls, cand = "既存（不変・上書き禁止）", p
        elif cat.startswith("DEP_") and not cat.startswith("DEP_FETCH_PIN") or (cat == "DEP_FETCH_PIN"):
            if overlap:
                cls, cand = "参照のみ（main既存M20台帳と同一固定参照）", "収納せず固定SHA参照（engine/baselines/f-sq-n3-20261130/evidence/Dependencies.json に既載）"
            else:
                cls, cand = "参照のみ（固定コミット参照）", "収納せず固定SHA参照。収納台帳（Storage_Inventory）に固定SHA・実バイトSHA-256を保持"
        elif cat == "ENGINE_STATIC_FETCH":
            cls, cand = "参照のみ（固定コミット参照・エンジン静的参照）", "収納せず固定SHA参照"
        elif cat == "ENGINE_B11-4":
            cls, cand = "新規追加（実行エンジン・固定コピー）", "engine/rp024/b11-4-engine/" + name
        elif cat in ("DELIV_B12-12", "DELIV_B12-14"):
            sub = "b12-12-policy-compliant-off" if cat == "DELIV_B12-12" else "b12-14-crisis-financing-on"
            base = "engine/rp024/" + sub + "/"
            if ext == "log":
                cls, cand = "中間引継ぎ保持（handoff枝に残置）", "収納せず（実行ログ。必要時は固定SHAで参照）"
            elif ext == "html":
                cls, cand = "新規追加（比較UI原本。public/反映は範囲外・留保）", base + "ui/" + name
            elif ext in ("py", "sh"):
                cls, cand = "新規追加（実装・再現コード）", base + "code/" + name
            elif name in ("Manifest.csv", "SHA256SUMS.txt"):
                cls, cand = "新規追加（保全台帳。自己非列挙規則を維持）", base + name
            elif ext == "md":
                cls, cand = "新規追加（報告・再現手順）", base + name
            elif name.startswith("Native_") or name in ("Annual.csv",):
                cls, cand = "新規追加（ネイティブ年次・財政原本）", base + "results/native/" + name
            else:
                cls, cand = "新規追加（結果台帳・入力・検証記録）", base + "results/" + name
        else:   # Claude納品
            sub = {"DELIV_CLAUDE_B12-12CHK": "b12-12-independent-check", "DELIV_CLAUDE_B12-15": "b12-15-crisis-financing-independent-check", "DELIV_CLAUDE_B12-16": "b12-16-fiscal-cap-discontinuity"}[cat]
            rel = p.split("/", 2)[2]
            base = "reviews/RP-024/" + sub + "/"
            if ext == "log":
                cls, cand = "中間引継ぎ保持（handoff枝に残置）", "収納せず（検算ログ）"
            else:
                cls, cand = "新規追加（独立検算・診断の証跡）", base + rel
        conflict = "なし"
        if cand and "/" in cand and not cand.startswith(("収納せず", "engine/baselines")) and cand in main_tree:
            conflict = "同名パスがmain既存（衝突）"
        if cat == "MAIN_EXISTING_M20":
            conflict = "既存（変更禁止）"
        inv_rows.append(dict(
            id=f"S{i:04d}", category=cat, categories_all="|".join(sorted(r["cats"])),
            source_repo="spe-flatvat/SPE", source_commit=r["commit"], source_path=p,
            sha256=sha_col, bytes=size_col, expected_origin=";".join(origin),
            verify_state=state, prior_evidence=r["prior"], use=r["use"],
            dependents=";".join(sorted(r["dependents"]))[:300],
            storage_class=cls, storage_candidate=cand, main_conflict=conflict,
            main_m20_ledger_overlap="あり" if overlap else "なし"))
    first = {}
    for x in inv_rows:
        x["duplicate_of"] = ""
        if not x["sha256"] or x["category"] == "MAIN_EXISTING_M20":
            continue
        folder = x["source_path"].rsplit("/", 1)[0]
        if x["sha256"] in first and first[x["sha256"]][1] != folder and x["storage_class"].startswith("新規追加") and x["source_path"].rsplit("/", 1)[-1] not in ("Manifest.csv", "SHA256SUMS.txt"):
            x["duplicate_of"] = first[x["sha256"]][0]
            x["storage_class"] = "参照のみ（別フォルダの同一バイト。先行行を正とし再収納しない）"
            x["storage_candidate"] = "収納せず（" + first[x["sha256"]][0] + " と同一実バイト。同名同内容でも別フォルダの原本として固定参照を保持）"
        elif x["sha256"] not in first and x["storage_class"].startswith("新規追加"):
            first[x["sha256"]] = (x["id"], folder)
    cols = list(inv_rows[0].keys())
    with open(os.path.join(out, "Storage_Inventory.csv"), "x", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader(); w.writerows(inv_rows)
    # ---- 静的依存解析
    stdlib = set(sys.stdlib_module_names)
    edges = []
    present = {(r["commit"], r["path"]) for r in ordered}
    commit_set = {r["commit"] for r in ordered}
    unresolved = Counter()
    unres_rows = []
    scanned = 0
    third = Counter()
    def edge(src, typ, tgt, detail="", state=""):
        edges.append(dict(consumer=src, edge_type=typ, target=tgt, detail=detail, resolution=state))
    for r in ordered:
        c, p = r["commit"], r["path"]
        name = p.rsplit("/", 1)[-1]
        src = f"{c[:8]}:{p}"
        if r["cats"] and any(x.startswith("DEP_") for x in r["cats"]):
            for d in sorted(r["dependents"]):
                edge(d, "FIXED_DEPENDENCY", src, ";".join(sorted(r["origin"]))[:120], "RETRIEVED" if r["actual"] else "UNRETRIEVABLE")
        ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
        if r["category"] == "MAIN_EXISTING_M20" or r["actual"] is None:
            continue
        if not (ext in ("py", "sh") or name in ("Settings.json", "Stages.json", "git")):
            continue
        if r["category"].startswith("DELIV_CLAUDE"):
            pass
        data = blob(c, p)
        if len(data) > 1_000_000:
            continue
        txt = data.decode("utf-8", "replace")
        scanned += 1
        if ext == "py":
            try:
                t = ast.parse(txt)
                for n in ast.walk(t):
                    mods = []
                    if isinstance(n, ast.Import):
                        mods = [x.name for x in n.names]
                    elif isinstance(n, ast.ImportFrom) and n.level == 0 and n.module:
                        mods = [n.module]
                    for m in mods:
                        top = m.split(".")[0]
                        if top in stdlib:
                            kind = "stdlib"
                        elif top in ("numpy", "pandas", "playwright", "openpyxl", "scipy"):
                            kind = "THIRD_PARTY_EXTERNAL"
                        elif top + ".py" in ENGINE_FILES:
                            kind = "ENGINE_MODULE_IN_LEDGER"
                        else:
                            sib = p.rsplit("/", 1)[0] + "/" + top + ".py"
                            if (c, sib) in present:
                                kind = "LOCAL_IN_LEDGER"
                            elif blob(c, sib) is not None:
                                kind = "LOCAL_SIBLING_NOT_IN_LEDGER"
                            else:
                                kind = "LOCAL_OR_ENGINE_MODULE_UNRESOLVED"
                        if kind != "stdlib":
                            third[(top, kind)] += 1
                        edge(src, "IMPORT", top, m, kind)
            except SyntaxError as e:
                edge(src, "IMPORT", "(parse-error)", str(e)[:80], "UNPARSED")
        for pat, typ in ((r"subprocess|os\.system|Popen", "SUBPROCESS"), (r"\bcurl\b|urllib|requests\.", "NETWORK_FETCH"), (r"\bworktree\b", "GIT_WORKTREE"),
                         (r"\bexec\(|\bcompile\(|__import__|importlib", "DYNAMIC_EXEC"), (r"raw\.githubusercontent\.com|codeload", "GITHUB_URL")):
            m = re.findall(pat, txt)
            if m:
                edge(src, "DYNAMIC_PATTERN", typ, f"{len(m)}件", "STATIC_PATTERN")
        for sh in sorted(set(re.findall(r"\b[0-9a-f]{40}\b", txt))):
            if sh in commit_set:
                edge(src, "SHA_REFERENCE", sh[:12], "固定コミット（台帳に在り）", "IN_LEDGER")
            else:
                unresolved[sh] += 1
                t = g("cat-file", "-t", sh).stdout.decode().strip() or "not-in-local-repo"
                edge(src, "SHA_REFERENCE", sh[:12], f"台帳コミット集合に無い40桁16進。local repo上の型={t}", "NOT_IN_LEDGER_" + t.upper().replace("-", "_"))
                unres_rows.append(dict(sha=sh, git_type=t, referenced_by=src))
        for hp in sorted(set(re.findall(r"handoff/[A-Za-z0-9_.\-/]+", txt)))[:40]:
            edge(src, "PATH_REFERENCE", hp, "文字列中のhandoff相対パス", "STATIC_STRING")
    with open(os.path.join(out, "Unresolved_References.csv"), "x", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["sha", "git_type", "referenced_by"], lineterminator="\n")
        w.writeheader(); w.writerows(unres_rows)
    m20commits = {k[0] for k in m20set}
    summ_extra = dict(ledger_commits_also_in_m20_ledger=sorted(c[:12] for c in commit_set & m20commits))
    with open(os.path.join(out, "Dependency_Map.csv"), "x", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["consumer", "edge_type", "target", "detail", "resolution"], lineterminator="\n")
        w.writeheader(); w.writerows(edges)
    summ = dict(inventory_rows=len(inv_rows), commits=len(commit_set), by_category=dict(Counter(x["category"] for x in inv_rows)),
                verify_state=dict(Counter(x["verify_state"] for x in inv_rows)), storage_class=dict(Counter(x["storage_class"] for x in inv_rows)),
                m20_overlap=sum(x["main_m20_ledger_overlap"] == "あり" for x in inv_rows), problems=[list(k) for k in problems],
                scanned_text_files=scanned, edges=dict(Counter(e["edge_type"] for e in edges)),
                non_stdlib_imports={f"{k[0]}|{k[1]}": v for k, v in third.items()}, not_in_ledger_sha_count=len(unresolved),
                **summ_extra, conflicts=sum(x["main_conflict"].startswith("同名") for x in inv_rows))
    json.dump(summ, open(os.path.join(out, "Ledger_Summary.json"), "x"), ensure_ascii=False, indent=1)
    print(json.dumps(summ, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    finish(*main())
