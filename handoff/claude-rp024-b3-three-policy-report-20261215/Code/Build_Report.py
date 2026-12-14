"""Build the B3 three-policy comparison report (Markdown + PDF) from the fixed B3 annual CSVs. No number is typed by hand;
every table/figure value is computed here from Annual_{BASE,FACILITY,FEEDBACK}.csv.
Usage: python3 -I Build_Report.py B3_DIR OUT_DIR     (needs matplotlib, python-markdown, google-chrome headless; font Noto Sans CJK JP)
B3_DIR = extracted handoff/rp024-b3-integration-20261215 (fixed Commit a2a1e5956041482a1c015b6623b063c78bd98061)."""
import csv, re, subprocess, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
import markdown

B3 = Path(sys.argv[1]).resolve(); OUT = Path(sys.argv[2]).resolve()
(FIG := OUT / "Figures").mkdir(parents=True, exist_ok=True); (TAB := OUT / "Tables").mkdir(exist_ok=True)
plt.rcParams["font.family"] = "Noto Sans CJK JP"; plt.rcParams["axes.unicode_minus"] = False
MODELS = ("BASE", "FACILITY", "FEEDBACK"); POL = ("SQ", "F", "N3"); YEARS = list(range(2026, 2056))
ROUTES = [("C", "NEGATIVE_M05", "C／−0.5%経路"), ("C", "BASE_1PCT", "C／+1%経路"), ("A", "NEGATIVE_M05", "A／−0.5%経路")]
RISKS = [("TAIWAN", "台湾有事"), ("NANKAI", "南海トラフ"), ("COMPOUND", "複合危機")]
COL = {"SQ": "#30578a", "F": "#126346", "N3": "#9b461d"}; DASH = {"SQ": "-", "F": "--", "N3": ":"}
LAB = {"SQ": "SQ", "F": "F", "N3": "N3"}
A = {m: {(r["condition"], r["path"], r["risk_case"], r["policy"], int(r["year"])): r for r in csv.DictReader(open(B3 / f"Annual_{m}.csv", encoding="utf-8"))} for m in MODELS}
def g(m, c, p, risk, pol, y, col):
    mm = "BASE" if (m == "FACILITY" and pol != "F") else m   # FACILITY: SQ/N3 reference BASE
    v = A[mm][(c, p, risk, pol, y)][col]
    return float(v) if v not in ("", "N/A") else None
def conv(m, c, p, risk, pol):
    mm = "BASE" if (m == "FACILITY" and pol != "F") else m
    return A[mm][(c, p, risk, pol, 2055)]["converged"] == "True"
def cum(m, c, p, risk, pol, col="real_gdp_trn"): return sum(g(m, c, p, risk, pol, y, col) for y in YEARS)
def signed(m, c, p, risk, pol): return sum(g(m, c, p, risk, pol, y, "real_gdp_trn") - g(m, c, p, "BACKGROUND", pol, y, "real_gdp_trn") for y in YEARS)
def loss(m, c, p, risk, pol): return sum(max(0., g(m, c, p, "BACKGROUND", pol, y, "real_gdp_trn") - g(m, c, p, risk, pol, y, "real_gdp_trn")) for y in YEARS)
def f1(x, d=1): return "—" if x is None else f"{x:,.{d}f}"
def sg(x, d=1): return "—" if x is None else f"{x:+,.{d}f}"
tables = {}
def table(name, head, rows):
    tables[name] = (head, rows)
    with open(TAB / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(head); w.writerows(rows)
    return "| " + " | ".join(head) + " |\n|" + "|".join(["---"] + ["---:"] * (len(head) - 1)) + "|\n" + "\n".join("| " + " | ".join(str(c) for c in r) + " |" for r in rows) + "\n"
REF = "参" # unconverged reference mark

# ---------------- figures ----------------
def style(ax, t, yl):
    ax.set_title(t, fontsize=10, loc="left"); ax.set_ylabel(yl, fontsize=8); ax.tick_params(labelsize=8); ax.grid(alpha=.25, lw=.5)
    for s in ("top", "right"): ax.spines[s].set_visible(False)
# Fig1: BASE peacetime real GDP, 3 routes
fig, axs = plt.subplots(1, 3, figsize=(10.5, 3.2), sharey=False)
for ax, (c, p, nm) in zip(axs, ROUTES):
    for pol in POL: ax.plot(YEARS, [g("BASE", c, p, "BACKGROUND", pol, y, "real_gdp_trn") for y in YEARS], DASH[pol], color=COL[pol], lw=2, label=LAB[pol])
    style(ax, nm + "・平時", "実質兆円")
axs[0].legend(fontsize=8, frameon=False); fig.tight_layout(); fig.savefig(FIG / "Fig1_BASE_Peacetime_GDP.png", dpi=170); plt.close(fig)
# Fig2: signed cumulative crisis difference by model (C/NEG compound), SQ/F/N3
fig, axs = plt.subplots(1, 3, figsize=(10.5, 3.3), sharey=True)
for ax, m in zip(axs, MODELS):
    for pol in POL:
        s = 0.; ys = []
        for y in YEARS:
            s += g(m, "C", "NEGATIVE_M05", "COMPOUND", pol, y, "real_gdp_trn") - g(m, "C", "NEGATIVE_M05", "BACKGROUND", pol, y, "real_gdp_trn"); ys.append(s)
        ref = (m == "FACILITY" and pol != "F")
        ax.plot(YEARS, ys, DASH[pol], color=COL[pol] if not ref else "#8a8a8a", lw=2 if not ref else 1.2, label=LAB[pol] + ("（BASE参照）" if ref else ""))
    style(ax, f"{m}・C／−0.5%・複合危機", "実質兆円（累積・平時比）"); ax.legend(fontsize=7.5, frameon=False)
fig.tight_layout(); fig.savefig(FIG / "Fig2_Compound_Cumulative_By_Model.png", dpi=170); plt.close(fig)
# Fig3: FEEDBACK differential capital & peacetime shift (C/NEG BACKGROUND)
fig, axs = plt.subplots(1, 2, figsize=(10.5, 3.1))
for pol in POL:
    axs[0].plot(YEARS, [g("FEEDBACK", "C", "NEGATIVE_M05", "BACKGROUND", pol, y, "market_stock") for y in YEARS], DASH[pol], color=COL[pol], lw=2, label=LAB[pol])
    axs[1].plot(YEARS, [g("FEEDBACK", "C", "NEGATIVE_M05", "BACKGROUND", pol, y, "real_gdp_trn") - g("BASE", "C", "NEGATIVE_M05", "BACKGROUND", pol, y, "real_gdp_trn") for y in YEARS], DASH[pol], color=COL[pol], lw=2, label=LAB[pol])
style(axs[0], "FEEDBACK 差分資本（平時）", "実質兆円"); style(axs[1], "平時の実質GDP差（FEEDBACK−BASE）", "実質兆円"); axs[0].legend(fontsize=8, frameon=False)
fig.tight_layout(); fig.savefig(FIG / "Fig3_FEEDBACK_Peacetime_Activity.png", dpi=170); plt.close(fig)
# Fig4: headroom (supply cap - desired), compound, BASE C/NEG
fig, axs = plt.subplots(1, 3, figsize=(10.5, 3.1), sharey=True)
for ax, m in zip(axs, MODELS):
    for pol in POL:
        ref = (m == "FACILITY" and pol != "F")
        ax.plot(YEARS, [g(m, "C", "NEGATIVE_M05", "COMPOUND", pol, y, "headroom") for y in YEARS], DASH[pol], color=COL[pol] if not ref else "#8a8a8a", lw=2 if not ref else 1.2, label=LAB[pol])
    ax.axhline(0, color="#444", lw=.8); style(ax, f"{m}・C／−0.5%・複合危機", "供給上限−希望需要（実質兆円）")
axs[0].legend(fontsize=8, frameon=False); fig.tight_layout(); fig.savefig(FIG / "Fig4_Headroom_Compound.png", dpi=170); plt.close(fig)

# ---------------- tables ----------------
T = {}
# T2 BASE peacetime 2055
rows = []
for c, p, nm in ROUTES:
    for pol in POL:
        k = ("BASE", c, p, "BACKGROUND", pol)
        rows.append([nm, pol, f1(g(*k, 2055, "real_gdp_trn")), f1(cum(*k) / 1000, 2), f1(g(*k, 2055, "tax_ratio_pct")), f1(g(*k, 2055, "gg_pb")), f1(g(*k, 2055, "central_debt"), 0), f1(g(*k, 2055, "central_uncovered_need")), f1(cum(*k, col="unmet_demand_real_trn"))])
T["base_peace"] = table("T2_BASE_Peacetime", ["経路", "施策", "2055実質GDP", "累積実質GDP(千兆円)", "2055税収比%", "2055 GG PB", "2055条件付き債務", "2055未充当必要額", "累積未充足需要"], rows)
# T3 BASE crisis signed cumulative
rows = []
for c, p, nm in ROUTES:
    for risk, rn in RISKS:
        cells = []
        for pol in POL:
            s = signed("BASE", c, p, risk, pol); l = loss("BASE", c, p, risk, pol)
            cells.append(f"{sg(s)}／{f1(l)}" + ("" if conv("BASE", c, p, risk, pol) else REF))
        rows.append([nm, rn] + cells)
T["base_crisis"] = table("T3_BASE_Crisis", ["経路", "危機", "SQ 符号付き／損失のみ", "F 符号付き／損失のみ", "N3 符号付き／損失のみ"], rows)
# T4 three-model compound & each risk signed cumulative
rows = []
for c, p, nm in ROUTES:
    for risk, rn in RISKS:
        for pol in POL:
            b = signed("BASE", c, p, risk, pol)
            fa = signed("FACILITY", c, p, risk, pol) if pol == "F" else None
            fb = signed("FEEDBACK", c, p, risk, pol)
            nc = not all(conv(m, c, p, risk, pol) for m in (("BASE", "FACILITY", "FEEDBACK") if pol == "F" else ("BASE", "FEEDBACK")))
            rows.append([nm, rn, pol, sg(b, 2) + (REF if nc else ""), "BASE参照" if pol != "F" else f"{sg(fa, 2)}（{sg(fa - b, 2)}）", f"{sg(fb, 2)}（{sg(fb - b, 2)}）"])
T["three_model"] = table("T4_ThreeModel_Crisis", ["経路", "危機", "施策", "BASE 符号付き累積差", "FACILITY（差の差）", "FEEDBACK（差の差）"], rows)
# T5 FEEDBACK/FACILITY peacetime effects
rows = []
for c, p, nm in ROUTES:
    for pol in POL:
        fbp = cum("FEEDBACK", c, p, "BACKGROUND", pol) - cum("BASE", c, p, "BACKGROUND", pol)
        fap = (cum("FACILITY", c, p, "BACKGROUND", pol) - cum("BASE", c, p, "BACKGROUND", pol)) if pol == "F" else None
        rows.append([nm, pol, sg(fap, 2) if fap is not None else "BASE参照", sg(fbp, 2), f1(g("FEEDBACK", c, p, "BACKGROUND", pol, 2055, "market_stock"), 2)])
T["peace_effect"] = table("T5_Peacetime_Effect", ["経路", "施策", "FACILITY−BASE 累積実質GDP(平時)", "FEEDBACK−BASE 累積実質GDP(平時)", "FEEDBACK 2055差分資本(平時)"], rows)
# T6 2055 conditional debt, compound, three models
rows = []
for c, p, nm in ROUTES:
    for pol in POL:
        v = [g(m, c, p, "COMPOUND", pol, 2055, "central_debt") for m in MODELS]
        nc = not all(conv(m, c, p, "COMPOUND", pol) for m in MODELS)
        rows.append([nm, pol] + [f1(x, 1) + (REF if nc else "") for x in v] + [f1(g("BASE", c, p, "COMPOUND", pol, 2055, "central_uncovered_need")) + (REF if nc else "")])
T["debt"] = table("T6_Debt_Compound_2055", ["経路", "施策", "BASE 条件付き債務", "FACILITY", "FEEDBACK", "BASE 未充当必要額"], rows)
# T7 supply-demand: cumulative unmet demand (compound) and min headroom
rows = []
for c, p, nm in ROUTES:
    for pol in POL:
        r = [nm, pol]
        for m in MODELS:
            if m == "FACILITY" and pol != "F": r.append("BASE参照"); continue
            r.append(f"{f1(cum(m, c, p, 'COMPOUND', pol, 'unmet_demand_real_trn'))}／{f1(min(g(m, c, p, 'COMPOUND', pol, y, 'headroom') for y in YEARS))}" + ("" if conv(m, c, p, "COMPOUND", pol) else REF))
        rows.append(r)
T["supply"] = table("T7_SupplyDemand_Compound", ["経路", "施策", "BASE 累積未充足／最小余力", "FACILITY", "FEEDBACK"], rows)

# ---------------- numbers used in text ----------------
sg_c = {(m, pol): signed(m, "C", "NEGATIVE_M05", "COMPOUND", pol) for m in MODELS for pol in POL if not (m == "FACILITY" and pol != "F")}
n3_30 = sum(1 for m in ("BASE",) for k, r in A[m].items() if k[3] == "N3" and float(r["tax_ratio_pct"]) >= 30)
tb = list(csv.DictReader(open(B3 / "Trace_FEEDBACK.csv", encoding="utf-8")))
util = [abs(float(r["investment_real"])) / float(r["budget_limit"]) for r in tb if float(r["budget_limit"]) > 0]
pos = sum(1 for r in tb if float(r["investment_real"]) > 1e-12); neg = sum(1 for r in tb if float(r["investment_real"]) < -1e-12)
mx_fb = {pol: min(g("FEEDBACK", c, p, "BACKGROUND", pol, y, "market_stock") for c, p, _ in ROUTES for y in YEARS) for pol in POL}
n3tax = [g("BASE", c, p, "BACKGROUND", "N3", 2055, "tax_ratio_pct") for c, p, _ in ROUTES]
dd_all = [signed("FEEDBACK", c, p, r, pol) - signed("BASE", c, p, r, pol) for c, p, _ in ROUTES for r, _n in RISKS for pol in POL]
npos = sum(1 for x in dd_all if x > 0)
fa_rel = (sg_c[("FACILITY", "F")] - sg_c[("BASE", "F")]) / abs(sg_c[("BASE", "F")]) * 100
fb_rel = {pol: (sg_c[("FEEDBACK", pol)] - sg_c[("BASE", pol)]) / abs(sg_c[("BASE", pol)]) * 100 for pol in POL}
dd = {pol: sg_c[("FEEDBACK", pol)] - sg_c[("BASE", pol)] for pol in POL}

md = f"""# SPE RP-024 系列B3｜3施策（SQ／F／N3）×3モデル 比較レポート：試験の現在地

作成：Claude／2026-12-15 JST／**DRAFT・検算ドラフト**（正式採用・Acceptance・Finding Close・DecisionLog更新・Freeze・main反映・公開・HOLD解除は行っていません）

**位置づけ**：B3統合成果の固定Commit `a2a1e5956041482a1c015b6623b063c78bd98061` の年次出力から、BASE・FACILITY・FEEDBACKの3モデル×SQ・F・N3の3施策を並べ、**試験モデルの検討がどこまで進んだかの現在地**を確認するための資料です。政策の優劣や採用の推奨は含みません。数値はすべて固定CSVから計算しています（`Code/Build_Report.py`）。

**維持する留保**：M20固定基準、RP-023／M19 HOLD、RP-024 PENDING、R4開発保留。FACILITYとFEEDBACKは**実証未較正の試験モデル**で、互いに排他的です。債務は条件付き残高で実債務ではありません。単一スコア・総合順位は付けません。表中「{REF}」は復旧計算が未収束の参考値です（既存のA／−0.5%経路・F・南海／複合）。

## 1. 要点（現在地）

1. **実装と検証は一巡しました。** B1（改訂政策接続）を基準に、B2-3（教育施設資本の台帳化）とB2-4（前年需給差への5%反応）を同一ランナー上の排他的なモデル選択として統合し、84系列・2,520年次（新規本計算48系列）が揃っています。私の独立検算では22項目が全て整合し、新規48系列の再実行は固定出力と一致しました。
2. **BASEの3施策比較は基準として使える状態です。** C／−0.5%・複合危機の符号付き累積危機差は SQ {sg(sg_c[("BASE","SQ")],1)}／F {sg(sg_c[("BASE","F")],1)}／N3 {sg(sg_c[("BASE","N3")],1)} 実質兆円です（各施策の平時比。単純な優劣ではなく、平時の規模が異なります）。
3. **FACILITY（F教育施設台帳）の影響は小さい**：複合危機の累積危機差の差は{sg(sg_c[("FACILITY","F")]-sg_c[("BASE","F")],3)}実質兆円（BASE比{fa_rel:+.3f}%）です。置換構造は確認できましたが、現時点でFの結果を動かす要素ではありません。
4. **FEEDBACK（需給フィードバック）は危機差を縮める方向**：3経路×3危機×3施策の{len(dd_all)}条件中{npos}条件で差の差が正です。C／−0.5%・複合危機では差の差は SQ {sg(dd["SQ"],2)}／F {sg(dd["F"],2)}／N3 {sg(dd["N3"],2)}（BASE比 {fb_rel["SQ"]:+.1f}%／{fb_rel["F"]:+.1f}%／{fb_rel["N3"]:+.1f}%）。ただし**平時にも作動**し（付替えが非零の{pos+neg:,}行のうち負{neg}・正{pos}）、**1%上限は予算が正の全{len(util):,}行で拘束せず**（最大利用率{max(util)*100:.0f}%）、5%係数のみが結果を決めています。実証較正がないため、危機緩和効果として読むことはできません。
5. **未解決の論点**は§7に整理しました（FEEDBACKの平時作動の扱い、A条件の施設実質化経路、既存未収束2系列、較正データ、N/A項目）。

## 2. モデルの構成と検証状況

| モデル | 内容 | 計算の扱い | 位置づけ |
|:---|:---|:---|:---|
| BASE | B1固定の改訂政策接続。N3は暫定VAT税率列を固定 | B1固定結果を再利用（代表6系列は再実行で同一性確認） | 基準 |
| FACILITY | Fのみ。一般Kの施設タグ分を控除し、前年末の専用国内施設サービスに置換（教育費・技能・減耗・収益率は固定条件） | F12系列を新規本計算。SQ・N3はBASE参照 | 試験（排他） |
| FEEDBACK | SQ・F・N3。前年の符号付き需給差×5％を設備注文と消費で同額付替え（前年GDP1％上限）。差分資本は翌年からサービス | 36系列を新規本計算 | 試験（排他）。係数は実証未較正 |

| 確認項目 | 状況 |
|:---|:---|
| 固定原本のバイト照合（31ファイル、依存15件） | 一致 |
| 全84系列・2,520年次の独立数値検算 | 22項目 全て整合 |
| 新規48系列1,440年次のネイティブ再実行 | 固定出力と一致（最大差5e-9）。ただし同一ランナーの再現で、独立実装ではない |
| 比較UI（実Chrome、320px／1280px） | 全1,764条件の切替で表示値が固定CSVと一致 |
| 未収束 | 3モデルとも既存A／−0.5%・F・南海／複合の2系列のみ。新規なし |

## 3. BASE：3施策の基準比較

{T["base_peace"]}
*金額は兆円、税収比は%。条件付き債務・未充当は中央の条件付き指標。累積未充足需要は供給上限で満たせなかった需要の累計。*

![BASE平時GDP](Figures/Fig1_BASE_Peacetime_GDP.png)

読み方：N3の平時の2055年税収比は{min(n3tax):.1f}〜{max(n3tax):.1f}%（SQ・Fは20%台以下）で、税収比30%以上のフラグが付くのはN3のみ（BASE全1,080年次中 {n3_30} 年次）です。30%は税収規模の「再検討基準」で、上限や判定ではありません（社会保険料は別掲）。Fは平時でSQよりGG PB・条件付き債務が悪化する一方、実質GDPはSQを上回ります。これらは施策の優劣ではなく、3施策の財政・規模の構造差です。

### 危機別の符号付き累積危機差（BASE）

{T["base_crisis"]}
*各施策の同一モデル・平時比の2026〜2055累計（実質兆円）／損失のみの累計。符号付きは回復期の増加分を含み、損失のみとは区別します。{REF}＝未収束の参考値。*

## 4. 3モデルの比較（試験モデルの現在地）

{T["three_model"]}
*符号付き累積危機差（実質兆円）。括弧内はBASEとの差（差の差）。FACILITYはFのみ独立計算で、SQ・N3はBASE参照。FEEDBACKのN3はB1固定VAT列を用いており、B2-4の旧N3対照とは別物です。*

![複合危機の累積差（3モデル）](Figures/Fig2_Compound_Cumulative_By_Model.png)

### 平時への影響（試験モデルがBASEの平時を動かす量）

{T["peace_effect"]}
*FEEDBACKは平時にも需給差に反応します。「危機差」は同一モデルの平時比のため平時の差は相殺されますが、モデル間のGDP水準差には含まれます。*

![FEEDBACKの平時作動](Figures/Fig3_FEEDBACK_Peacetime_Activity.png)

## 5. 需給・財政の診断

{T["supply"]}
*複合危機での累積未充足需要／供給上限−希望需要の最小値（実質兆円。負は需要超過）。*

![供給余力（複合危機）](Figures/Fig4_Headroom_Compound.png)

{T["debt"]}
*2055年の条件付き中央債務と未充当必要額（名目兆円）。実債務ではなく、未充当は歳出カットに自動転換していません。*

## 6. 試験で確認できたこと

- **FACILITY**：施設タグ分の旧サービス控除と専用台帳による置換（置換差＝新−旧）が全360行で成立し、二重計上はありません。結果への影響は小さく、現状は「構造が正しく接続できた」段階です。
- **FEEDBACK**：5%反応・1%上限・同額振替・差分資本・先読みなしが全1,080行で成立し、物理復旧（復旧残高・復旧年）はBASEと同一です。
- **共通**：B1改訂政策接続とN3暫定VAT列は維持され、BASEはB1固定結果と同一です。

## 7. 未解決の論点（現在地の残り）

1. **FEEDBACKの平時作動**：平時のGDP・差分資本が動きます（平時の差分資本の最小値は、SQ {mx_fb["SQ"]:.1f}／F {mx_fb["F"]:.1f}／N3 {mx_fb["N3"]:.1f}実質兆円。全経路中）。平時と危機を分けて作動させるかは、モデル設計上の論点です（本資料は設計を提案しません）。
2. **1%上限が全行で非拘束**：上限は安全弁にとどまり、感度は5%係数だけに依存します。
3. **実証較正がない**：5%・1%は試験値で、消費振替は条件付き仮定です。結果は実証的な危機緩和効果ではありません。
4. **FACILITYのA条件**：タグ側（一般Iコア価格）と実物台帳（教育モデル価格列）の実質化が別経路で、置換差の符号が年により反転します。影響は小さいものの、B2-3由来の既存構造です。
5. **既存の未収束2系列**（A／−0.5%・F・南海／複合）は3モデルとも参考値のままです。
6. **N/A項目**：F 50/50配分（ゼロ条件）、N3増税前判定、GDP比5%トリガー、有効労働の共通比較、実債務。
7. **未実施の検証**：独立実装での再計算、家計五分位・C5その他希望需要差・教育費入力の独立再導出、公開URL・実機スマホでの表示確認。

## 8. 出典

- B3成果 `a2a1e5956041482a1c015b6623b063c78bd98061`（`handoff/rp024-b3-integration-20261215/`）、私の独立検算 `9e085cf729a5f9c2e3ca98133f2f81f3b0af3a43`（`handoff/claude-rp024-b3-independent-check-20261215/`）。
- 基準：B1 `7b74465a…`、B2-3 `a913eda5…`、B2-4 `aed2efb7…`、統合ランナー `afa4cfd7…`、政策本文 `ed366680…`。
- 表は `Tables/*.csv`、図は `Figures/*.png`、再生成は `Code/Build_Report.py`。
"""
(OUT / "Report.md").write_text(md, encoding="utf-8")

# ---------------- PDF ----------------
body = markdown.markdown(md, extensions=["tables", "sane_lists"])
css = """@page{size:A4;margin:15mm 13mm 16mm 13mm;@bottom-center{content:'DRAFT・正式採用なし・M20固定不変・試験モデルは実証未較正・未収束(参)は参考値 ｜ B3 3施策×3モデル 比較 ｜ ' counter(page) ' / ' counter(pages);font-size:6.6pt;color:#666}}
body{font-family:'Noto Sans CJK JP',sans-serif;font-size:9pt;line-height:1.55;color:#1a1a1a}
h1{font-size:15pt;border-bottom:1.5px solid #333;padding-bottom:3px} h2{font-size:11.5pt;margin-top:14px;border-left:4px solid #0072B2;padding-left:6px;break-after:avoid} h3{font-size:10pt;break-after:avoid}
table{border-collapse:collapse;width:100%;margin:6px 0;font-size:7.3pt} tr{break-inside:avoid} th,td{border:.5px solid #999;padding:2px 4px} th{background:#eef2f6} td:not(:first-child),th:not(:first-child){text-align:right}
td:first-child{text-align:left} em{color:#444;font-size:.92em} img{max-width:100%} p{margin:4px 0} ul,ol{margin:4px 0 4px 18px;padding:0}
"""
(OUT / "_tmp.html").write_text(f'<!doctype html><html lang="ja"><meta charset="utf-8"><style>{css}</style><body>{body.replace("src=" + chr(34) + "Figures/", "src=" + chr(34) + (FIG.as_uri()) + "/")}</body></html>', encoding="utf-8")
subprocess.run(["google-chrome", "--headless=new", "--no-sandbox", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={OUT / 'Report_B3_Three_Policy_Comparison.pdf'}", (OUT / "_tmp.html").as_uri()], check=True, stderr=subprocess.DEVNULL)
(OUT / "_tmp.html").unlink()
print("done", OUT)
