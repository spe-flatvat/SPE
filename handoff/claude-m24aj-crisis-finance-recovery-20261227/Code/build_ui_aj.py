#!/usr/bin/env python3
"""build_ui_aj.py DELIVERY_DIR M24AI_UI_HTML -> DELIVERY_DIR/UI/Comparison_M24aj_Standalone.html (single file, no network).
Run with python3 -I -B.  M24AI_UI_HTML is the fixed delivery 3db46d09 .../UI/Comparison_M24ai_Standalone.html; its embedded
data supplies the unchanged tables and the M24ai-only sensitivities.  All M24aj and M24ai-setting series come from Data/."""
import json
import sys
from pathlib import Path

import pandas as pd

root, old_html = Path(sys.argv[1]), Path(sys.argv[2])
text = old_html.read_text(encoding="utf-8")
start = text.index("const D=") + len("const D=")
D = json.JSONDecoder().raw_decode(text[start:])[0]
A = pd.read_csv(root / "Data/Annual_Comparison.csv")
C = pd.read_csv(root / "Data/Constraint_Years.csv").fillna("")
S = pd.read_csv(root / "Data/Strict_Runs.csv").fillna("")
YEARS, P = D["years"], ("SQ", "F", "N3")

NEW = [("recovery_backlog_real", "未復旧の資本（年末・実質）", "兆円", "stock", 1),
       ("public_recon_delivered_real", "復旧の実行量：公費（実質）", "兆円", "flow", 1),
       ("private_recon_delivered_real", "復旧の実行量：民間（実質）", "兆円", "flow", 1),
       ("fin_dividend_unpaid", "金融部門の未払配当（年末）", "兆円", "stock", 1),
       ("nfc_loans", "企業の借入（年末）", "兆円", "stock", 1),
       ("row_bond_purchase", "ROW債の購入", "兆円", "flow", 1)]
MULT = {"consumption_deflator": 100, "employed_persons": 1e-4}
keys = [m["key"] for m in D["metrics"]]
D["metrics"] += [dict(key=k, label=l, unit=u, kind=kd, digits=dg) for k, l, u, kd, dg in NEW]
allkeys = keys + [k for k, *_ in NEW]


def clean(s, mult):
    return [None if pd.isna(v) else round(float(v) * mult, 6) for v in s]


def series(scenario, variant, policy):
    g = A[(A.scenario == scenario) & (A.variant == variant) & (A.policy == policy)].set_index("year").reindex(YEARS)
    if g.real_gdp.isna().any():
        raise ValueError(("missing run", scenario, variant, policy))
    return {k: clean(g[k], MULT.get(k, 1)) for k in allkeys}


old = D["series"]
for v in old.values():
    for k, *_ in NEW:
        v[k] = [None] * len(YEARS)
S_new = {}
for k, v in old.items():          # M24ah peace sensitivities and M24ai-only sensitivities stay
    if k.split("_")[0] in ("H", "TWQ", "CPQ", "CPX", "CPFZ"):
        S_new[k] = v

TW_T = "2027年に台湾有事（損失5%を5年で回復、物価+5ポイント、資本毀損27.8兆円）。"
NK_T = "2031年に南海トラフ（損失10%を20年で回復、資本毀損約100兆円）。"
BG_T = "地域災害と気候災害の背景ショック。"
NEWC = "金融部門の配当は手元の現金の範囲（残りは未払）。復旧は公費＝政府の資本形成、民間＝企業の更新投資で、実行できた分だけ資本が戻る。ROW債は支払いの残りで購入。"
OLDC = "復旧の公費だけを接続し、資本の修復は予定どおり。ROW債は支払いの残りで購入。"
BAND = {"TW": [[2027, 2031, "台湾"]], "NK": [[2031, 2050, "南海"]], "CP": [[2027, 2031, "台湾"], [2031, 2050, "南海", 11]]}
LAB = {"BG": "背景ショック（災害・気候）", "TW": "台湾有事2027", "NK": "南海トラフ2031", "CP": "複合（台湾＋南海）"}
TXT = {"BG": BG_T, "TW": TW_T + BG_T, "NK": NK_T + BG_T, "CP": TW_T + NK_T + BG_T}
scen = [dict(key="NONE", label="平時（イベントなし）", group="peace", bands=[], note="リスクイベントなし。新しい切替を入れてもM24ahと同じ値。",
             cases={p: f"NONE_{p}" for p in P})]
for p in P:
    S_new[f"NONE_{p}"] = series("NONE", "K", p)


def add(key, label, group, scenario, variant, note, policies=P):
    for p in policies:
        S_new[f"{key}_{p}"] = series(scenario, variant, p)
    scen.append(dict(key=key, label=label, group=group, bands=BAND.get(scenario, []), note=note,
                     cases={p: f"{key}_{p}" for p in policies}))


for s in LAB:
    add(s, LAB[s], "main", s, "K", TXT[s] + NEWC)
for s in LAB:
    add(s + "_AI", LAB[s] + "（M24ai構成）", "prev", s, "M24ai", TXT[s] + (OLDC if s != "BG" else "ROW債は支払いの残りで購入。"))
for s in ("TW", "NK", "CP"):
    add("FZ_" + s, LAB[s] + "：N3の消費税を復旧中は凍結", "sens", s, "FZ",
        "N3のみ。未復旧の資本がある年は、消費税の引上げを延期する。発動条件と期間は正式本文で未定義のため感度。", ("N3",))
add("PS_CP", "複合：復旧の公費を75%", "sens", "CP", "PS075", "資本毀損の固定部品が定義する感度値（公費75%）。")
for s in ("NK", "CP"):
    add("DIV_" + s, LAB[s] + "：配当の現金上限だけ", "sens", s, "DIV_ONLY", "M24ai構成に、配当の現金上限だけを加えた切り分け。")
    add("FUND_" + s, LAB[s] + "：復旧の資金裏付けだけ", "sens", s, "FUNDED_ONLY", "M24ai構成の公費接続を、資金裏付けつき復旧に替えた切り分け。")
scen += [dict(x, label=x["label"] + "（M24ai）") for x in D["scenarios"] if x["key"] in ("TWQ", "CPQ", "CPX", "CPFZ")]
scen += [x for x in D["scenarios"] if x["group"] == "psens"]
D["series"], D["scenarios"] = S_new, scen


def pct(v):
    return f"{v * 100:+.2f}%"


def signed(v, d=1):
    return f"{0.0 if abs(v) < 0.5 * 10 ** -d else v:+,.{d}f}"


def recovery_year(gap, onset):
    g = gap.loc[onset:]
    if g.min() >= -.005:
        return "下落が0.5%以内"
    for y in range(int(g.idxmin()) + 1, 2056):
        if (g.loc[y:] >= -.005).all():
            return f"{y}年"
    return "未回復"


def frame(key):
    return pd.DataFrame(S_new[key], index=YEARS).astype(float)


effects = {k: v for k, v in D["effects"].items() if k in ("TWQ", "CPQ", "CPX", "CPFZ")}
for sc in scen:
    if sc["group"] not in ("main", "prev", "sens") or sc["key"] in effects:
        continue
    k = sc["key"]
    onset = 2031 if (k.startswith("NK") or k.endswith("_NK")) else 2028 if k.startswith("BG") else 2027
    effects[k] = {}
    for ref in ("NONE", "BG"):
        if ref == "BG" and k.startswith("BG"):
            continue
        rk = "NONE" if ref == "NONE" else ("BG_AI" if sc["group"] == "prev" else "BG")
        labels, values = [], {}
        for p in sc["cases"]:
            a, b = frame(f"{k}_{p}"), frame(f"{rk}_{p}")
            rows = []
            for m, lab in (("real_gdp", "実質GDP"), ("consumption_volume", "家計消費（実質）"),
                           ("household_cash_income_real", "実質の現金所得"), ("investment_real", "固定資本形成")):
                gap = a[m] / b[m] - 1
                g = gap.loc[onset:]
                rows += [(lab + "：最大の下落", pct(g.min())), (lab + "：谷の年", str(int(g.idxmin()))),
                         (lab + "：回復年", recovery_year(gap, onset)), (lab + "：2055年の差", pct(gap.loc[2055]))]
            for m, lab in (("real_gdp", "実質GDPの累計差（兆円）"), ("consumption_volume", "実質消費の累計差（兆円）"),
                           ("tax_total", "税の累計差（兆円）"), ("social_contributions", "社会保険料の累計差（兆円）")):
                rows.append((lab, signed((a[m] - b[m]).sum())))
            for m, lab in (("government_debt", "政府総債務の差 2055年（兆円）"), ("government_net_debt", "政府純債務の差 2055年（兆円）"),
                           ("government_unpaid", "政府の未払の差 2055年（兆円）"), ("row_unpaid", "ROW未払の差 2055年（兆円）"),
                           ("household_deposit", "家計預金の差 2055年（兆円）")):
                rows.append((lab, signed(a[m].loc[2055] - b[m].loc[2055])))
            rows.append(("就業者の差（固定定義に経路なし）", signed(a.employed_persons.loc[2055] - b.employed_persons.loc[2055], 0)))
            labels = [l for l, _ in rows]
            values[p] = [v for _, v in rows]
        effects[k][ref] = dict(labels=labels, values=values)
D["effects"] = effects


def span(text):
    if text == "":
        return "なし"
    ys = sorted(int(float(x)) for x in str(text).split(";") if x != "")
    out, s = [], None
    for y in ys:
        if s is None:
            s = q = y
        elif y == q + 1:
            q = y
        else:
            out.append((s, q))
            s = q = y
    out.append((s, q))
    return "、".join(f"{u}" if u == v else f"{u}–{v}" for u, v in out) + "年"


CMAP = {"NONE": ("NONE", "K"), "PS_CP": ("CP", "PS075")}
for s in LAB:
    CMAP[s], CMAP[s + "_AI"] = (s, "K"), (s, "M24ai")
for s in ("TW", "NK", "CP"):
    CMAP["FZ_" + s] = (s, "FZ")
for s in ("NK", "CP"):
    CMAP["DIV_" + s], CMAP["FUND_" + s] = (s, "DIV_ONLY"), (s, "FUNDED_ONLY")
cons = {k: v for k, v in D["constraints"].items() if k in ("TWQ", "CPQ", "CPX", "CPFZ")}
labels = ["供給能力が制約した年数（29年中）", "政府の未払がある年", "金融部門の現金がマイナスの年", "金融部門の現金の最小（兆円）",
          "金融部門の未払配当がある年", "復旧の未実施がある年", "復旧の未実施の合計（実質・兆円）", "消費税率が予定より低い年（N3の審査）",
          "反復回数の最大（上限1800）"]
for k, (s, v) in CMAP.items():
    x = C[(C.scenario == s) & (C.variant == v)].set_index("policy")
    values = {}
    for p in x.index:
        r = x.loc[p]
        total = r.recovery_unexecuted_total
        values[p] = [f"{int(r.supply_bound_years)}年", span(r.government_unpaid_years), span(r.fin_cash_negative_years),
                     f"{float(r.fin_cash_minimum) + 0.0:,.1f}".replace("-0.0", "0.0"), span(r.fin_dividend_unpaid_years),
                     "—" if total == "" else span(r.recovery_unexecuted_years), "—" if total == "" else f"{float(total):,.2f}",
                     span(r.n3_vat_below_plan_years) if p == "N3" else "—", str(int(r.max_iterations))]
    cons[k] = dict(labels=labels, values=values)
D["constraints"] = cons


def stext(s, p):
    r = S[(S.scenario == s) & (S.policy == p)].iloc[0]
    if r.result == "COMPLETED_30Y":
        return "30年完走"
    if "Limited STOP" not in r.stop_message:
        return "停止（別の理由）"
    return f"{int(float(r.stop_year))}年で停止（不足{-float(r.shortfall_trn):.2f}兆円）"


D["strict"] = [[LAB[s], *[stext(s, p) for p in P]] for s in LAB]
D["notConnected"] = [
    ["復旧費の公費・民間の割合", "固定部品の実験値50:50（未較正）。正式値にしない"],
    ["被災資本の官民別の所有", "固定部品が推計していない。民間設備・生産資本として扱う"],
    ["住宅・家財・在庫の被害と家計の復旧負担", "固定部品の対象外で未接続"],
    ["復旧の資材輸入・通常投資の転用の個別計上", "既存の輸入比率と供給上限に任せ、個別には未接続"],
    ["金融部門の銀行と保険の分離", "所得・移転の流れは部門合計で、分離できない（限定STOP）"],
    ["F：危機時の50:50配分の一時停止", "配分自体が本線で未接続のためSTOP"],
    ["F：広基化の延期条件", "条件が未定義でSTOP"],
    ["N3：凍結・延期の発動基準・期間・再開条件", "未定義。本線は既存の成長条件のみ（凍結は感度）"],
    ["死傷・避難による労働投入の減少", "固定定義に係数がなく未接続"],
    ["新しい危機・経済停止", "追加していない"]] + [r for r in D["notConnected"] if r[0].startswith(("F：増収", "F：法人税", "F：就業者", "N3：法人", "N3：配当性向", "N3：相続", "N3：譲渡", "N3：就業支援", "半官営", "行動反応", "南海の直接", "石油"))]
tpl = (Path(__file__).parent / "ui.template.html").read_text(encoding="utf-8")
html = tpl.replace("/*DATA*/", json.dumps(D, ensure_ascii=False, separators=(",", ":"), allow_nan=False).replace("</", "<\\/"))
(root / "UI").mkdir(exist_ok=True)
(root / "UI/Comparison_M24aj_Standalone.html").write_text(html, encoding="utf-8")
print(len(html), len(S_new), len(scen))
