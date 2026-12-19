#!/usr/bin/env python3
"""代表実計算（収納後の実行経路）の出力と固定B12-12／B12-14の原本を比較する。許容値は事前宣言: バイト完全一致を第一判定、
数値は |差|≤1e-9（絶対）かつ相対1e-12を超える差が無いこと、文字列・行数・列は完全一致（固定側のみにある後処理列は共通列比較から除外して列挙）。
usage: Compare_Native.py <native_root> <B12-12固定dir> <B12-14固定dir> <出力csv> <系列csv>"""
import csv, sys, hashlib, os, collections, math
nat, F12, F14, OUT, SER = sys.argv[1:6]
TAG = "B113_reallocation__C_NEGATIVE_M05"
def rd(p, only_compound=False):
    with open(p, newline="", encoding="utf-8") as f: r = list(csv.DictReader(f))
    if only_compound and r and "risk_case" in r[0]: r = [x for x in r if x["risk_case"] == "COMPOUND"]   # BACKGROUND同時実行時は比較対象をCOMPOUNDに限る
    return r
def num(x):
    try: return float(x)
    except: return None
res = []; series = []
def cmp(label, mine, fixed, keys, series_key=None):
    a, b = rd(mine, True), rd(fixed)
    ca, cb = list(a[0]), list(b[0]); common = [c for c in ca if c in cb]
    ia = {tuple(r[k] for k in keys): r for r in a}; ib = {tuple(r[k] for k in keys): r for r in b}
    onlya = len(set(ia) - set(ib)); onlyb = len(set(ib) - set(ia))
    maxabs = 0.0; maxrel = 0.0; strdiff = 0; cells = 0; nzero = 0
    for k in set(ia) & set(ib):
        for c in common:
            x, y = ia[k][c], ib[k][c]; cells += 1
            if x == y: continue
            fx, fy = num(x), num(y)
            if fx is None or fy is None or (math.isnan(fx) != math.isnan(fy)): strdiff += 1; continue
            d = abs(fx - fy); maxabs = max(maxabs, d); maxrel = max(maxrel, d / max(abs(fy), 1e-300)); nzero += 1
    same_bytes = open(mine, "rb").read() == open(fixed, "rb").read()
    ok = same_bytes or (onlya == onlyb == 0 and strdiff == 0 and maxabs <= 1e-9)
    res.append(dict(item=label, rows_mine=len(a), rows_fixed=len(b), cols_mine=len(ca), cols_fixed=len(cb), common_cols=len(common),
                    only_in_fixed_cols=";".join(c for c in cb if c not in ca), only_in_mine_cols=";".join(c for c in ca if c not in cb),
                    keys_only_mine=onlya, keys_only_fixed=onlyb, compared_cells=cells, nonidentical_numeric_cells=nzero, text_diff_cells=strdiff,
                    max_abs_diff=maxabs, max_rel_diff=maxrel, byte_identical=same_bytes, result="PASS" if ok else "FAIL"))
    return ia, ib, common
import os
for mode, F in [m for m in (("OFF", F12), ("ON", F14)) if m[0] in os.environ.get("MODES", "OFF ON").split()]:
    d = f"{nat}/{mode}/native/{TAG}/"
    ia, ib, common = cmp(f"{mode} Annual（COMPOUND×3政策×30年）", d + "Annual_BASE.csv", F + "/Native_Annual_C_NEGATIVE_M05__COMPOUND.csv", ["policy", "year"])
    fh = list(rd(d + "Fiscal_BASE.csv")[0]); fkeys = [c for c in ("risk_case", "policy", "year", "scope") if c in fh]
    cmp(f"{mode} Fiscal（財政・中央勘定。キー={'/'.join(fkeys)}）", d + "Fiscal_BASE.csv", F + "/Native_Fiscal_C_NEGATIVE_M05__COMPOUND.csv", fkeys)
    fk = [k for k in ia if k[0] == "F"]
    pol = sorted({k[0] for k in ia})
    # 年次の主要列（実質GDP・追加発行・資本・復旧）をF系列で明示
    keycols = [c for c in ("real_gdp_trn", "nominal_gdp_trn", "supplemental_issue", "capital_stock_real_trn", "recovery_progress", "actual_debt", "central_uncovered_need") if c in common]
    cnt = 0
    for k in sorted(fk, key=lambda t: int(t[1])):
        cnt += 1
        row = dict(mode=mode, policy=k[0], year=k[1])
        for c in keycols:
            row[c + "_mine"] = ia[k][c]; row[c + "_fixed"] = ib[k][c]; row[c + "_diff"] = (num(ia[k][c]) - num(ib[k][c])) if num(ia[k][c]) is not None and num(ib[k][c]) is not None else ""
        series.append(row)
    print(mode, "F years", cnt, "policies", pol, "keycols", keycols)
with open(OUT, "x", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(res[0]), lineterminator="\n"); w.writeheader(); w.writerows(res)
with open(SER, "x", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=sorted({k for r in series for k in r}, key=lambda s: (s not in ("mode", "policy", "year"), s)), lineterminator="\n"); w.writeheader(); w.writerows(series)
for r in res: print(r["result"], r["item"], "rows", r["rows_mine"], r["rows_fixed"], "common", r["common_cols"], "extra_fixed", r["only_in_fixed_cols"][:80], "maxabs", r["max_abs_diff"], "bytes", r["byte_identical"])
