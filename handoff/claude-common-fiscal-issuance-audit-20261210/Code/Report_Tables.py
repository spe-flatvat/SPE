"""Print the markdown tables quoted in Report.md (so numbers in the report are generated, not retyped).
Usage: python3 -I Report_Tables.py DELIV_DIR > Results/Report_Tables.md"""
import csv
import sys
from pathlib import Path

D = Path(sys.argv[1])
R = D / "Results"
fl = float


def rd(p):
    return list(csv.DictReader(open(p, encoding="utf-8")))


def f(x, n=1):
    return x if x in ("N/A", "", "none") else f"{fl(x):,.{n}f}"


print("## T1 年度別参照(兆円)")
print("| 年度 | 新規国債 当初計画 | 最終計画/枠 | 決算 | 枠−決算 | 決算/名目GDP% | モデルcap/決算 | 借換債 | 総発行 | 普通国債残高 |")
print("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
for r in rd(R / "Reference_Fiscal_Summary.csv"):
    print(f"| {r['fiscal_year']} | {f(r['new_bonds_initial_plan'], 2)} | {f(r['new_bonds_final_plan_or_authorization'], 2)} | {f(r['new_bonds_settled'], 2)} | {f(r['final_plan_minus_settled'], 2)} | "
          f"{f(r['new_bonds_settled_pct_gdp'], 2)} | {f(r['model_cap_over_settled'], 2)} | {f(r['refunding_bonds'])} | {f(r['gross_issuance'])} | {f(r['ordinary_jgb_stock_end_fy'])} |")

P = rd(R / "Peacetime_Frames_Summary.csv")
pk = lambda ser, c, p, pol, fr, sh="0.0": next(r for r in P if (r["series"], r["condition"], r["path"], r["policy"], r["frame"], r["shift_pp"]) == (ser, c, p, pol, fr, sh))
print("\n## T2 平時(C4.3併用): 枠別の未充当・必要額ピーク(C NEGATIVE_M05 / C BASE_1PCT / A NEGATIVE_M05)")
print("| 経路 | 政策 | 枠 | 未充当年数 | 初年 | 累計未充当(兆円) | 必要額ピーク(兆円, %GDP) | 2055債務(%GDP) | 2055純利払(%GDP) |")
print("|---|---|---|---:|---:|---:|---:|---:|---:|")
for c, p in (("C", "NEGATIVE_M05"), ("C", "BASE_1PCT"), ("A", "NEGATIVE_M05")):
    for pol in ("SQ", "F", "N3"):
        for fr in ("FIXED", "GDP_LINK", "REF_FY19", "REF_FY21", "CAPOFF"):
            r = pk("C43_COMBINED", c, p, pol, fr)
            print(f"| {c} {p} | {pol} | {fr} | {r['uncovered_years']} | {r['first_uncovered_year']} | {f(r['cumulative_uncovered'])} | {f(r['peak_need'])} ({f(r['peak_need_pct_gdp'], 2)}%) | {f(r['debt_2055'], 0)} ({f(r['debt_2055_pct_gdp'], 0)}%) | {f(r['net_interest_2055'])} ({f(r['net_interest_2055_pct_gdp'], 2)}%) |")
print("\n## T3 金利感度(外生・借入利率のみ・期首残高全額即時再評価): 固定cap と cap無し診断")
print("| 経路 | 政策 | +pp | 固定cap 未充当年数 | 固定cap 累計未充当 | cap無し 必要額ピーク(%GDP) | cap無し 2055純利払(%GDP) | cap無し 2055債務(%GDP) |")
print("|---|---|---:|---:|---:|---:|---:|---:|")
for c, p in (("C", "NEGATIVE_M05"), ("C", "BASE_1PCT")):
    for pol in ("SQ", "F", "N3"):
        for sh in ("0.0", "1.0", "2.0"):
            a, b = pk("C43_COMBINED", c, p, pol, "FIXED", sh), pk("C43_COMBINED", c, p, pol, "CAPOFF", sh)
            print(f"| {c} {p} | {pol} | {sh} | {a['uncovered_years']} | {f(a['cumulative_uncovered'])} | {f(b['peak_need'])} ({f(b['peak_need_pct_gdp'], 2)}%) | {f(b['net_interest_2055'])} ({f(b['net_interest_2055_pct_gdp'], 2)}%) | {f(b['debt_2055'], 0)} ({f(b['debt_2055_pct_gdp'], 0)}%) |")
print("\n## T3b 2026年の金利ヘッドルーム(固定cap・基準): 借入利率が何pp上がると初年からcapが拘束するか")
print("| 経路 | 政策 | ヘッドルーム(pp) | 全期間最小(pp) |")
print("|---|---|---:|---:|")
for c, p in (("C", "NEGATIVE_M05"), ("C", "BASE_1PCT")):
    for pol in ("SQ", "F", "N3"):
        r = pk("C43_COMBINED", c, p, pol, "FIXED")
        print(f"| {c} {p} | {pol} | {f(r['rate_headroom_pp_2026'], 2)} | {f(r['min_rate_headroom_pp'], 2)} |")
try:
    S = rd(D / "Results" / "Recovery_Runs" / "Summary.csv")
except FileNotFoundError:
    sys.exit(0)
sm = {(r["condition"], r["path"], r["policy"], r["mode"]): r for r in S}
print("\n## T4 復興(実ランナー): R1/R2×cap倍率の分離(C NEGATIVE_M05 / C BASE_1PCT / A NEGATIVE_M05)")
print("| 経路 | 政策 | モード | 2055残高(兆円実質) | 累計GDP損失 | 資金拘束年 | 物理拘束年 | 累計修復(実質) | 超過件数 | 最大超過 |")
print("|---|---|---|---:|---:|---:|---:|---:|---:|---:|")
for c, p in (("C", "NEGATIVE_M05"), ("C", "BASE_1PCT"), ("A", "NEGATIVE_M05")):
    for pol in ("SQ", "F", "N3"):
        for m in ("R1_CAP1", "R2_CAP1", "R1_CAP17", "R2_CAP17", "GDPLINK_R2", "REF19_R2", "REF21_R2", "REF20_R2", "REGIME_R2", "CAPOFF"):
            if (c, p, pol, m) in sm:
                r = sm[c, p, pol, m]
                print(f"| {c} {p} | {pol} | {m} | {f(r['backlog_2055'], 2)} | {f(r['cumulative_loss'], 1)} | {r['funding_years']} | {r['physical_years']} | {f(r['cumulative_repairs_real'], 1)} | {r['nominal_room_violations']} | {f(r['max_excess_nominal'], 3)} |")
print("\n## T5 当年名目公費超過の対処候補(R1_CAP1 / R2_CAP17 の27経路×政策×年)")
print("| モード | 超過件数(全270ジョブ年) | 最大超過(兆円) | 反復回数最大 | 未収束ジョブ | 累計修復(実質, 全ジョブ合計) | 累計GDP損失(全ジョブ合計) | 2055残高合計 |")
print("|---|---:|---:|---:|---:|---:|---:|---:|")
for m in ("R1_CAP1", "R1_CAP1_CURBG", "R1_CAP1_BUF05", "R1_CAP1_BUF10", "R1_CAP1_ITER", "R2_CAP17", "R2_CAP17_CURBG", "R2_CAP17_BUF05", "R2_CAP17_BUF10", "R2_CAP17_ITER"):
    rs = [r for r in S if r["mode"] == m]
    if rs:
        print(f"| {m} | {sum(int(r['nominal_room_violations']) for r in rs)} | {max(fl(r['max_excess_nominal']) for r in rs):.4f} | {max(int(r['iterations']) for r in rs)} | {sum(1 for r in rs if r['converged'] == '0')} | "
              f"{sum(fl(r['cumulative_repairs_real']) for r in rs):,.1f} | {sum(fl(r['cumulative_loss']) for r in rs):,.1f} | {sum(fl(r['backlog_2055']) for r in rs):,.1f} |")
try:
    AS = rd(R / "Recovery_Frame_Accounts_Summary.csv")
except FileNotFoundError:
    sys.exit(0)
print("\n## T6 復興フレームの中央条件付き資金勘定(後処理): 各モード自身のcapでの未充当")
print("| 経路 | 政策 | モード | +pp | 未充当年数 | 累計未充当 | 必要額ピーク(%GDP) | 2055債務(%GDP) |")
print("|---|---|---|---:|---:|---:|---:|---:|")
for r in AS:
    if (r["condition"], r["path"]) == ("C", "NEGATIVE_M05") and r["mode"] in ("R1_CAP1", "R2_CAP1", "R2_CAP17", "GDPLINK_R2", "REF21_R2", "REGIME_R2", "CAPOFF") and r["shift_pp"] in ("0.0", "1.0"):
        print(f"| C NEGATIVE_M05 | {r['policy']} | {r['mode']} | {r['shift_pp']} | {r['uncovered_years']} | {f(r['cumulative_uncovered'])} | {f(r['peak_need_pct_gdp'], 2)}% | {f(r['debt_2055_pct_gdp'], 0)}% |")
