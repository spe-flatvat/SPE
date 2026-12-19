"""B12-13 更新優先振替・危機耐性の追加構造診断（静的。新規ネイティブ実計算なし）。固定台帳と固定コードの照合のみ。
使い方: python3 -I Diag13.py <入力ルート> <出力ディレクトリ>
入力ルート: T12(B12-12固定原本) C12(Claude B12-12独立検算原本) REPO(固定Commit取得済みローカルclone: B10-5 e841d10f, B10-4 c8c7f178)
許容: 水準1e-6、判定の零閾値1e-9、『極小』0.05兆円未満（診断用の分類閾値であり採否基準ではない）。事後に緩めない。"""
import sys, os, json, subprocess, io, warnings
import numpy as np, pandas as pd
warnings.simplefilter("ignore")
ROOT, OUTD = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]); os.makedirs(OUTD, exist_ok=True)
P = lambda *a: os.path.join(ROOT, *a)
ROUTES = ("A_NEGATIVE_M05", "C_NEGATIVE_M05", "C_BASE_1PCT"); RISKS = ("BACKGROUND", "TAIWAN", "NANKAI", "COMPOUND"); POLS = ("SQ", "F", "N3"); YRS = list(range(2026, 2056))
DELTA = 0.07790225103535901; Z = 1e-9; MINIMAL = 0.05
rows = []
def chk(cid, kind, status, desc, detail=""): rows.append(dict(id=cid, kind=kind, status=status, desc=desc, detail=detail))
def wcsv(df, n): df.to_csv(os.path.join(OUTD, n), index=False)
def git(commit, path):
    o = subprocess.run(["/usr/bin/git", "-C", P("REPO"), "show", f"{commit}:{path}"], capture_output=True)
    if o.returncode: raise RuntimeError((commit, path, o.stderr[:200]))
    return o.stdout
B105, B104 = "e841d10f4fe7cec66b3bd996be29101a9c3ab445", "c8c7f178a2da278c763b9eda1f7591ce96b7113b"
D105 = "handoff/rp024-b10-5-integrated-full-series-20261216/"; D104 = "handoff/rp024-b10-4-fiscal-crisis-resilience-20261216/"
INV = pd.read_csv(P("T12", "Investment.csv")); AN = pd.read_csv(P("T12", "Annual.csv")); RC = pd.read_csv(P("T12", "Recovery.csv")); ID = pd.read_csv(P("T12", "Investment_Decision.csv"))
for d in (INV, AN, RC): d["route"] = d.condition + "_" + d.path
ID = ID.rename(columns={"risk": "risk_case"})
NAT = {}
for r in ROUTES:
    for k in RISKS: NAT[(r, k)] = pd.read_csv(P("T12", f"Native_Annual_{r}__{k}.csv"))
nat = pd.concat([d.assign(route=r, risk_case=k) for (r, k), d in NAT.items()], ignore_index=True)
nat = nat[["route", "risk_case", "policy", "year", "b5_b125_target", "b5_b125_increment", "b5_b125_feedback", "b5_b125_policy_cash", "b5_b125_b4_cash", "b5_b125_income_main_delta", "b5_b125_legacy_table_C", "b5_b10_consumption_increment", "ordinary_room_unfloored", "room_frame", "central_uncovered_need", "public_reconstruction_nominal_trn", "funding_limit_work", "physical_limit", "workforce_limit_b8", "materials_limit_b8", "need_work", "work_units", "backlog_real_trn", "ordinary_room_nominal", "crisis_drag", "background_need", "direct_price_shock_pp"]]
KEY = ["route", "risk_case", "policy", "year"]

# ================= D3: 更新優先振替の拘束条件（固定Allocation.pyのmin条件を年次台帳で照合） =================
M = INV.merge(AN[KEY + ["real_gdp_trn", "desired_real_trn", "supply_potential_real_trn"]], on=KEY).merge(nat, on=KEY, suffixes=("", "_nat")).merge(ID[KEY + ["capital_sufficiency"]], on=KEY, how="left")
A = []
for r in M.itertuples():
    avail, fill = r.available_orders, r.delivery_ratio; ordinary = max(0., r.ordinary_authorized - r.displaced); wear = DELTA * r.capital_open
    delivered = avail * fill; dord = min(avail, ordinary) * fill; room = max(0., r.real_gdp_trn - delivered - r.allocation_protected_work)
    donor_raw = max(0., r.consumption_increment) * fill; donor = min(donor_raw, room); unfilled = max(0., min(avail, ordinary) - dord); wgap = max(0., wear - delivered)
    shift = min(donor, unfilled, wgap) if r.year > 2026 else 0.
    terms = dict(donor=donor, unfilled=unfilled, wear_gap=wgap)
    zi, zr, zu, zw = r.consumption_increment <= Z, (r.consumption_increment > Z and room <= Z), unfilled <= Z, wgap <= Z
    if r.year == 2026: cause = "初年(振替なし)"
    elif shift >= MINIMAL:
        cause = "発動(拘束=" + {"donor": "供与可能額", "unfilled": "通常投資未納入", "wear_gap": "減耗相当不足"}[min(terms, key=terms.get)] + ")"
    else:
        lab = "不発動" if shift <= Z else "極小"
        cause = lab + "(" + ("消費増分≦0" if zi else "資源余力0(room)" if zr else "通常投資未納入0=納入比1" if zu else "減耗相当不足0=形成≧減耗" if zw else "複合小(" + min(terms, key=terms.get) + ")") + ")"
    A.append(dict(route=r.route, risk_case=r.risk_case, policy=r.policy, year=r.year, consumption_increment=r.consumption_increment, delivery_ratio=fill, available_orders=avail, ordinary_orders=ordinary, wear=wear, delivered=delivered,
                  room=room, donor=donor, unfilled_ordinary=unfilled, wear_gap=wgap, shift_recalc=shift, shift_ledger=r.allocation_transfer, z_increment_le0=int(zi), z_room0=int(zr), z_unfilled0=int(zu), z_weargap0=int(zw),
                  n_zero_terms=int(zi or zr) + int(zu) + int(zw), cause=cause, desired=r.desired_real_trn, capacity=r.supply_potential_real_trn, demand_bound=int(r.desired_real_trn < r.supply_potential_real_trn - 1e-9),
                  capital_sufficiency=r.capital_sufficiency, target=r.b5_b125_target, feedback=r.b5_b125_feedback, policy_cash=r.b5_b125_policy_cash, b4_cash=r.b5_b125_b4_cash, income_main_delta=r.b5_b125_income_main_delta, increment_eq_native=abs(r.consumption_increment - r.b5_b125_increment)))
A = pd.DataFrame(A); wcsv(A, "Allocation_Binding_Annual.csv")
dev = float((A.shift_recalc - A.shift_ledger).abs().max()); ie = float(A.increment_eq_native.max())
chk("A-recalc", "静的検算", "PASS" if dev < 1e-6 else "FAIL", "固定Allocation.pyの式（振替=min(供与可能額, 通常投資未納入, 減耗相当不足)、供与可能額=min(max(0,消費増分)×納入比, 資源余力)、資源余力=max(0,GDP−納入−保護復旧施工)）を1,080年次台帳から自前で再構成し台帳の振替と照合", f"max|差|={dev:.3g}")
chk("A-increment", "静的検算", "PASS" if ie < 1e-9 else "FAIL", "振替が使う消費増分(Investment.csv)と、B12-5の消費増分(Native b5_b125_increment)が全1,080年次で同一（SQ/F/N3で定義は共通。N3の旧『C−旧表C』差引きはB12-5パッチで『C』に統一済み）", f"max={ie:.3g}")
S = []
for (r, k, p), x in A[A.year > 2026].groupby(["route", "risk_case", "policy"]):
    c = x.cause.str.replace(r"\(.*\)", "", regex=True).value_counts()
    S.append(dict(route=r, risk_case=k, policy=p, years=len(x), active_years=int((x.shift_recalc >= MINIMAL).sum()), minimal_years=int(((x.shift_recalc > Z) & (x.shift_recalc < MINIMAL)).sum()), inactive_years=int((x.shift_recalc <= Z).sum()), total_shift=x.shift_recalc.sum(),
                  years_increment_le0=int(x.z_increment_le0.sum()), years_room0=int(x.z_room0.sum()), years_unfilled0=int(x.z_unfilled0.sum()), years_weargap0=int(x.z_weargap0.sum()), years_demand_bound=int(x.demand_bound.sum()),
                  mean_increment=x.consumption_increment.mean(), mean_policy_cash=x.policy_cash.mean(), mean_delivery_ratio=x.delivery_ratio.mean(), mean_unfilled=x.unfilled_ordinary.mean(), mean_weargap=x.wear_gap.mean(), mean_donor=x.donor.mean(),
                  years_capital_surplus=int((x.capital_sufficiency > 1 + 1e-9).sum())))
S = pd.DataFrame(S); wcsv(S, "Allocation_Binding_Summary.csv")
bgS = S[S.risk_case == "BACKGROUND"].set_index(["route", "policy"])
chk("A-bg", "静的診断", "INFO", "平時の更新優先振替（29年中）: 発動年・振替累計・拘束条件の年数（消費増分≦0／未納入0／減耗不足0）", bgS[["active_years", "minimal_years", "inactive_years", "total_shift", "years_increment_le0", "years_unfilled0", "years_weargap0", "years_demand_bound"]].round(2).reset_index().to_json(orient="records", force_ascii=False))
n3 = A[(A.policy == "N3") & (A.year > 2026)]
chk("A-N3-cash", "静的診断", "INFO", "N3で消費増分≦0となる年のうち、B12-5の政策現金(policy_cash)が負である年の割合。N3の増分が負になる主因は政策による家計現金の純減（高税率経路）で、基準定義の非対称ではない", f"増分≦0年={int(n3.z_increment_le0.sum())}/{len(n3)}, うちpolicy_cash<0={int(((n3.z_increment_le0 == 1) & (n3.policy_cash < 0)).sum())}年; policy_cash平均 SQ={A[(A.policy=='SQ')&(A.year>2026)].policy_cash.mean():.3f} F={A[(A.policy=='F')&(A.year>2026)].policy_cash.mean():.3f} N3={n3.policy_cash.mean():.3f}")
ex = A[(A.year > 2026) & (A.policy == "N3") & (A.z_increment_le0 == 1)]
chk("A-N3-others", "静的診断", "INFO", "N3で消費増分≦0の年に、他の条件（通常投資未納入・減耗相当不足・資源余力）がなお正である年数。ここで消費増分が正なら振替が可能かは『他条件の静的余地』であり、実際に振替が起きる量・望ましさを示さない", f"他の3項がすべて正の年={int(((ex.unfilled_ordinary > Z) & (ex.wear_gap > Z) & (ex.room > Z)).sum())}/{len(ex)}年; 未納入平均={ex.unfilled_ordinary.mean():.3f} 減耗不足平均={ex.wear_gap.mean():.3f} room平均={ex.room.mean():.3f}")
sqf = A[(A.policy.isin(["SQ", "F"])) & (A.year > 2026)]
chk("A-SQF", "静的診断", "INFO", "SQ・Fで不発動・極小の年の拘束条件内訳（件数）", sqf[sqf.shift_recalc < MINIMAL].cause.value_counts().to_json(force_ascii=False))
chk("A-N3-all", "静的診断", "INFO", "N3で不発動・極小の年の拘束条件内訳（件数）、および発動年数", json.dumps({"不発動・極小": n3[n3.shift_recalc < MINIMAL].cause.value_counts().to_dict(), "発動(≧0.05)": int((n3.shift_recalc >= MINIMAL).sum()), "年次数": len(n3)}, ensure_ascii=False))
db = A[(A.year > 2026) & (A.demand_bound == 1)]
chk("A-demand", "静的検算", "PASS" if (db.z_unfilled0.mean() == 1 and db.shift_recalc.max() <= Z) else "FAIL", "需要拘束年（希望需要<供給能力）は納入比=1で通常投資未納入0、よって更新優先振替は構造的に0（全該当年）。供給拘束で初めて未納入が生じるため、需要余力のある年は振替の前提が存在しない", f"需要拘束年={len(db)}件、うち未納入0={int(db.z_unfilled0.sum())}件、振替最大={db.shift_recalc.max():.3g}")
chk("A-surplus", "静的診断", "INFO", "設備余剰・合理的縮小との関係: 資本充足度>1（資本が必要量超）の年数と、その年の減耗相当不足>0の件数。余剰時に振替が働かないことは設備の過剰な更新を避ける側に働く（値判断でなく構造記述）", f"資本充足度>1の年={int((A.capital_sufficiency > 1 + 1e-9).sum())}、うち減耗相当不足>0={int(((A.capital_sufficiency > 1 + 1e-9) & (A.wear_gap > Z)).sum())}、うち振替発動={int(((A.capital_sufficiency > 1 + 1e-9) & (A.shift_recalc >= MINIMAL)).sum())}")
drv = A[(A.year > 2026) & (A.z_increment_le0 == 1)].copy()
drv["driver"] = np.where((drv.policy_cash < -1) & (drv.b4_cash < 0), "政策現金負担+B4自然現金減", np.where(drv.policy_cash < -1, "政策現金負担(主)", np.where(drv.b4_cash < 0, "B4自然現金減(主)", "その他(所得フィードバック等)")))
DRV = drv.groupby(["route", "policy", "driver"]).size().unstack(fill_value=0).reset_index(); wcsv(DRV, "Increment_NonPositive_Drivers.csv")
chk("A-driver", "静的診断", "INFO", "消費増分≦0の年の駆動要因（政策現金が−1兆超の純減／B4自然現金が負）の年数。N3は経路を問わず政策現金負担が主因。C＋1%ではSQ・FもB4自然現金の減少で増分が負となり、振替が不発動になる（N3固有ではない）", DRV.to_json(orient="records", force_ascii=False))
# 振替累計（C−0.5%平時など）
tot = S.groupby(["route", "risk_case", "policy"]).total_shift.sum().unstack().round(2)
wcsv(tot.reset_index(), "Allocation_Total_Shift.csv")

# ================= D1: 復旧停止の発生条件 =================
R = RC.merge(nat[KEY + ["ordinary_room_unfloored", "room_frame", "central_uncovered_need", "public_reconstruction_nominal_trn", "crisis_drag", "background_need"]], on=KEY, how="left", suffixes=("", "_nat")).merge(AN[KEY + ["implicit_gdp_deflator", "central_debt", "gg_pb"]], on=KEY, how="left")
def binding(r):
    L = {"物理": r.physical_limit, "労働(B8)": r.workforce_limit_b8, "資材(B8)": r.materials_limit_b8, "財政": r.funding_limit_work}
    mn = min(L.values()); return "+".join(k for k, v in L.items() if abs(v - mn) < 1e-9) if pd.notna(mn) else ""
ST = []; SUMM = []
for (r, k, p), x in R[R.risk_case != "BACKGROUND"].groupby(["route", "risk_case", "policy"]):
    x = x.sort_values("year").set_index("year"); status = {}
    for y in YRS:
        b0, wu, nw = x.backlog_open_real_trn[y], x.work_units[y], x.need_work[y]
        later = any(x.work_units[z] > Z for z in range(y + 1, 2056))
        if x.backlog_real_trn[y] <= Z and b0 <= Z: s = "無損傷/復旧済"
        elif wu <= Z and not later: s = "停止(以後再開せず)"
        elif wu <= Z and any(x.work_units[z] > Z for z in range(2026, y)): s = "一時停止(施工開始後に中断・後に再開)"
        elif wu <= Z: s = "動員待ち(初回施工前)"
        elif wu < min(nw, x.physical_limit[y]) - 1e-9: s = "制約付き施工"
        else: s = "施工(必要量充足)"
        rr = x.loc[y]; ST.append(dict(route=r, risk_case=k, policy=p, year=y, status=s, backlog_open=b0, backlog_close=x.backlog_real_trn[y], need_work=nw, work_units=wu, physical_limit=rr.physical_limit, workforce_limit=rr.workforce_limit_b8, materials_limit=rr.materials_limit_b8, funding_limit_work=rr.funding_limit_work,
                                      binding_limit=binding(rr) if (nw > Z and b0 > Z) else "", ordinary_room_nominal=rr.ordinary_room_nominal, ordinary_room_unfloored=rr.ordinary_room_unfloored, room_frame=rr.room_frame, crisis_drag=rr.crisis_drag, background_need=rr.background_need,
                                      public_reconstruction_nominal=rr.public_reconstruction_nominal_trn, central_uncovered_need=rr.central_uncovered_need, central_debt=rr.central_debt, gg_pb=rr.gg_pb, deflator=rr.implicit_gdp_deflator))
    s = pd.DataFrame([t for t in ST if t["route"] == r and t["risk_case"] == k and t["policy"] == p]); stall = s[s.status == "停止(以後再開せず)"]
    fund = s[(s.need_work > Z) & (s.backlog_open > Z) & s.binding_limit.str.contains("財政")]
    onset = int(stall.year.min()) if len(stall) else None
    SUMM.append(dict(route=r, risk_case=k, policy=p, backlog_final=x.backlog_real_trn[2055], physical_clear_year=next((y for y in YRS if x.backlog_real_trn[y] <= Z and any(x.backlog_open_real_trn[z] > Z for z in range(2027, y + 1))), None),
                     stalled=int(len(stall) > 0), stall_onset=onset, stall_years=len(stall), last_funded_year=int(s[s.work_units > Z].year.max()) if (s.work_units > Z).any() else None, years_funding_binding=len(fund), years_physical_binding=int(s.binding_limit.str.contains("物理").sum()), years_workforce_binding=int(s.binding_limit.str.contains("労働").sum()), years_materials_binding=int(s.binding_limit.str.contains("資材").sum()),
                     temp_stop_years=int((s.status == "一時停止(施工開始後に中断・後に再開)").sum()), mobilization_wait_years=int((s.status == "動員待ち(初回施工前)").sum()), room_zero_years=int((s.ordinary_room_nominal <= Z).sum() - 0), first_room_zero=int(s[(s.ordinary_room_nominal <= Z) & (s.year > 2026)].year.min()) if ((s.ordinary_room_nominal <= Z) & (s.year > 2026)).any() else None,
                     min_room_unfloored=float(s[s.year > 2026].ordinary_room_unfloored.min()), uncovered_positive_years=int((s.central_uncovered_need > Z).sum()), uncovered_2055=float(s.central_uncovered_need.iloc[-1]), debt_2055=float(s.central_debt.iloc[-1]), need_work_2055=float(s.need_work.iloc[-1]),
                     nominal_per_work_last_funded=float(s[s.work_units > Z].tail(1).public_reconstruction_nominal.iloc[0] / s[s.work_units > Z].tail(1).work_units.iloc[0]) if (s.work_units > Z).any() else np.nan))
STd = pd.DataFrame(ST); SUMd = pd.DataFrame(SUMM); wcsv(STd, "Recovery_Stall_Annual.csv"); wcsv(SUMd, "Recovery_Stall_Summary.csv")
stalls = SUMd[SUMd.stalled == 1]
exp = {("A_NEGATIVE_M05", "COMPOUND", "F"), ("C_NEGATIVE_M05", "COMPOUND", "F"), ("C_NEGATIVE_M05", "NANKAI", "F")}
chk("B-ident", "静的検算", "PASS" if set(zip(stalls.route, stalls.risk_case, stalls.policy)) == exp else "FAIL", "復旧停止（施工量0のまま以後再開せず残工事あり）の系列を27危機系列810年次から独立に特定: F 3系列（A複合・C−0.5%複合・C−0.5%南海）のみ", stalls[["route", "risk_case", "policy", "stall_onset", "stall_years", "backlog_final", "last_funded_year", "first_room_zero"]].to_json(orient="records", force_ascii=False))
chk("B-cause", "静的診断", "INFO", "停止の発生条件: 停止3系列とも、通常財政余地(ordinary_room)が0（未床値は負）になった年に施工が止まり、物理・労働・資材の上限は余裕あり。財政が拘束した年数(binding_limit=財政)と他制約の年数", stalls[["route", "risk_case", "policy", "years_funding_binding", "years_physical_binding", "years_workforce_binding", "years_materials_binding", "min_room_unfloored", "uncovered_positive_years", "uncovered_2055"]].round(3).to_json(orient="records", force_ascii=False))
allf = SUMd[SUMd.years_funding_binding > 0]
chk("B-scope", "静的診断", "INFO", "財政が拘束した年を持つ危機系列（停止に至らない一時的な財政遅延を含む）27系列中の数と、停止との区別", f"財政拘束あり={len(allf)}系列、うち停止={int(allf.stalled.sum())}、施工開始後の一時停止(後再開)あり={int((SUMd.temp_stop_years > 0).sum())}系列、動員待ち(初回施工前)は全系列に存在。他の系列は物理上限(資材上限と同値)が主拘束")
cmp_ = []
for (r, k) in {(a, b) for a, b, c in exp}:
    for p in POLS:
        s = SUMd[(SUMd.route == r) & (SUMd.risk_case == k) & (SUMd.policy == p)].iloc[0]; cmp_.append(dict(route=r, risk=k, policy=p, stalled=s.stalled, first_room_zero=s.first_room_zero, backlog_final=s.backlog_final, debt_2055=s.debt_2055, uncovered_2055=s.uncovered_2055, min_room_unfloored=s.min_room_unfloored))
wcsv(pd.DataFrame(cmp_), "Recovery_Stall_vs_SQ_N3.csv")
chk("B-compare", "静的診断", "INFO", "停止系列と同一経路・危機のSQ・N3の対比（Fだけ停止する条件）", pd.DataFrame(cmp_).round(3).to_json(orient="records", force_ascii=False))
chk("B-distinct", "静的診断", "INFO", "物理復旧・GDP回復・家計回復・財政回復の区別: 停止3系列の回復年はSeries_Summary（再集計済）に別列で保持。物理復旧の未達は資金制約の帰結で、GDP/家計の回復年とは独立に判定される", "参照: B12-12 Series_Summary.csv(physical_clear_year/gdp_recovery_year/household_recovery_year/fiscal_recovery_year)")

# ================= B10-4/5 有限危機資金調達機構の固定仕様と固定台帳の確認 =================
fin = git(B104, D104 + "Finance.py").decode(); st = json.loads(git(B104, D104 + "Settings.json"))
chk("C-spec", "固定コード確認", "PASS" if (st["first_issue_year"], st["last_issue_year"], st["annual_cap_nominal_trn"], st["total_cap_nominal_trn"]) == (2028, 2055, 4.0, 40.0) and "extra = min(limit, max(0., used - nominal_room))" in fin and "def draw_limit" in fin else "FAIL",
    "B10-4固定コード(Finance.py)・Settings.jsonの仕様確認: 2028〜2055年のみ、年4兆円・累計40兆円、発行額=min(当年枠, max(0, 実現公費−通常財政余地))＝実現公費の不足分のみ、施工上限は『通常施工量＋枠/(価格×単価×公費割合)』で拡張、反復で価格・資材・余地を更新して発行残差を検査", json.dumps(st))
chk("C-nodup", "固定コード確認", "PASS" if ("step[name] += extra" in fin and "ordinary_issuance=step[\"net_issuance\"]-extra" in fin and "supplemental_interest=(r+shift)*tranche_open" in fin) else "FAIL",
    "二重計上防止と利払い: 追加分を中央普通勘定の所要資金から控除して追加純発行へ戻し(ordinary_issuance=純発行−追加)、追加元本は期末債務に含み、利払いは前期末(tranche_open)×既存条件付き金利で翌年から。追加元本の償還は未モデル化")
res = []; ok_all = True
for r in ROUTES:
    on = pd.read_csv(io.BytesIO(git(B105, D105 + f"Annual_{r}_ON.csv"))); off = pd.read_csv(io.BytesIO(git(B105, D105 + f"Annual_{r}_OFF.csv")))
    fi = pd.read_csv(io.BytesIO(git(B105, D105 + f"Fiscal_{r}_ON.csv"))); fi = fi[fi.scope == "CENTRAL"]
    for (k, p), x in on.groupby(["risk_case", "policy"]):
        x = x.sort_values("year").set_index("year"); cum = x.supplemental_issue.cumsum(); f = fi[(fi.risk_case == k) & (fi.policy == p)].sort_values("year").set_index("year")
        o = off[(off.risk_case == k) & (off.policy == p)].sort_values("year").set_index("year")
        iss = x.supplemental_issue.fillna(0)
        res.append(dict(route=r, risk_case=k, policy=p, total_issue=iss.sum(), max_annual=iss.max(), first_issue_year=int(iss[iss > 1e-9].index.min()) if (iss > 1e-9).any() else None, issue_years=int((iss > 1e-9).sum()), cum_le40=bool(cum.max() <= 40 + 1e-9), annual_le4=bool(iss.max() <= 4 + 1e-9), before2028=float(iss[iss.index < 2028].abs().sum()),
                        peacetime_zero=bool(k != "BACKGROUND" or iss.abs().sum() < 1e-12), interest_after_issue=bool(((x.supplemental_interest.fillna(0) > 1e-12) <= (cum.shift(1).fillna(0) > 1e-12)).all()),
                        ordinary_identity=float((f.ordinary_issuance - (f.net_issuance - f.supplemental_issue)).abs().max()) if len(f) else np.nan,
                        backlog_2055_off=o.backlog_real_trn.iloc[-1], backlog_2055_on=x.backlog_real_trn.iloc[-1], uncovered_2055_off=o.central_uncovered_need.iloc[-1], uncovered_2055_on=x.central_uncovered_need.iloc[-1], gdp_2055_diff=x.real_gdp_trn.iloc[-1] - o.real_gdp_trn.iloc[-1],
                        bg_on_equals_off=float((x.real_gdp_trn - o.real_gdp_trn).abs().max()) if k == "BACKGROUND" else np.nan))
RS = pd.DataFrame(res); wcsv(RS, "B10_5_Fixed_ON_Mechanism_Check.csv")
chk("C-ledger", "固定台帳確認", "PASS" if (RS.cum_le40.all() and RS.annual_le4.all() and (RS.before2028 < 1e-12).all() and RS.peacetime_zero.all() and RS.interest_after_issue.all() and RS.ordinary_identity.max() < 1e-6) else "FAIL",
    "B10-5固定台帳（36系列）で、累計≦40・年≦4・2028年前0・平時0・利払いは発行の翌年以降のみ・普通発行=純発行−追加（最大差1e-6未満）を確認。追加発行が起きた系列数と合計の範囲を併記", f"発行あり{int((RS.total_issue > 1e-9).sum())}系列/36、最大累計{RS.total_issue.max():.2f}、最大年額{RS.max_annual.max():.2f}、ordinary差最大{RS.ordinary_identity.max():.2g}、平時ON−OFF GDP差最大{RS.bg_on_equals_off.max():.2g}")
an = RS[RS.apply(lambda s: (s.route, s.risk_case, s.policy) in exp, axis=1)]
chk("C-analog", "固定参照(別版)", "INFO", "停止3系列に相当する固定B10-5(旧エンジン世代)のON/OFF結果。B12-12世代とは前提が異なり、B12-14のON発行額・復旧効果を示すものではない（静的不足額と新版ONの結果を同一視しない）", an[["route", "risk_case", "policy", "total_issue", "first_issue_year", "issue_years", "backlog_2055_off", "backlog_2055_on", "uncovered_2055_off", "uncovered_2055_on", "gdp_2055_diff"]].round(3).to_json(orient="records", force_ascii=False))
# 静的目安: 停止年の復旧公費(名目)の目安 = 物理上限の施工量×最後に資金が付いた年の名目/施工単位×物価比
est = []
for r in stalls.itertuples():
    s = STd[(STd.route == r.route) & (STd.risk_case == r.risk_case) & (STd.policy == r.policy)].set_index("year"); lf = int(r.last_funded_year)
    per_unit = r.nominal_per_work_last_funded; d0 = s.deflator[lf]; tot_ = 0.; years = 0; maxy = 0.
    for y in range(int(r.stall_onset), 2056):
        need_ = min(s.need_work[y], s.physical_limit[y], s.workforce_limit[y], s.materials_limit[y]); c = need_ * per_unit * s.deflator[y] / d0
        tot_ += c; years += 1; maxy = max(maxy, c)
    est.append(dict(route=r.route, risk_case=r.risk_case, policy=r.policy, stall_onset=r.stall_onset, years=years, static_nominal_need_per_year_max=maxy, static_nominal_need_total=tot_, annual_cap=4.0, cumulative_cap=40.0, within_annual_cap=maxy <= 4.0, within_cumulative_cap=tot_ <= 40.0,
                    note="静的目安(最後に資金が付いた年の名目/施工単位×物価比×物理・労働・資材の最小施工量)。B12-14のON発行額・復旧効果ではない"))
EST = pd.DataFrame(est); wcsv(EST, "Static_Shortfall_Guide.csv")
chk("C-static", "静的目安", "INFO", "停止3系列の停止期間の復旧公費不足の静的目安（名目兆円）と固定上限（年4・累計40）の関係。新版ONの発行額・復旧効果と断定しない（反復で価格・資材・余地が更新され、利払い・税収・GDP経路も変わる）", EST.round(3).drop(columns="note").to_json(orient="records", force_ascii=False))

# ================= D2: 平時需要余力・危機損失・見かけ改善との関係（Claude B12-12の成果を再利用） =================
CS = pd.read_csv(P("C12", "Results", "Cause_Decomposition_Summary.csv")); PC = pd.read_csv(P("C12", "Results", "Peacetime_Constraint_State.csv")); RT = pd.read_csv(P("C12", "Results", "Retally_Series_Independent.csv"))
sh_bg = S[S.risk_case == "BACKGROUND"][["route", "policy", "total_shift", "years_demand_bound", "years_increment_le0", "years_unfilled0"]].rename(columns={"total_shift": "bg_total_shift", "years_demand_bound": "bg_years_demand_bound", "years_increment_le0": "bg_years_increment_le0", "years_unfilled0": "bg_years_unfilled0"})
sh_cr = S[S.risk_case != "BACKGROUND"].groupby(["route", "risk_case", "policy"]).total_shift.sum().reset_index().rename(columns={"total_shift": "crisis_total_shift"})
D2 = CS.rename(columns={"risk": "risk_case"}).merge(sh_bg, on=["route", "policy"], how="left").merge(sh_cr, on=["route", "risk_case", "policy"], how="left").merge(RT.rename(columns={"risk": "risk_case"})[["route", "risk_case", "policy", "above_own", "apparent_years", "signed_own_bg", "signed_sq_bg"]], on=["route", "risk_case", "policy"], how="left").merge(SUMd[["route", "risk_case", "policy", "stalled", "stall_onset"]], on=["route", "risk_case", "policy"], how="left")
D2["delta_shift_crisis_minus_bg_total"] = D2.crisis_total_shift - D2.bg_total_shift
wcsv(D2, "Demand_Slack_Loss_Shift_Relation.csv")
n3d = D2[(D2.policy == "N3") & (D2.risk_case == "COMPOUND")][["route", "years_bg_demand_bound", "above_own", "apparent_years", "total_d_gdp", "bg_total_shift", "crisis_total_shift", "bg_years_increment_le0"]]
chk("D-N3", "静的診断(Claude B12-12再利用)", "INFO", "N3 複合危機: 平時需要拘束年数・危機上振れ年次・見かけ改善年次・累積損失・平時/危機の振替累計・消費増分≦0年数。算術上の同時成立であり、動学的因果寄与ではない", n3d.round(2).to_json(orient="records", force_ascii=False))
a94 = int(RT[RT.policy == "N3"].above_own.sum()); a168 = int(RT.apparent_years.sum()); dbn = PC.set_index(["route", "policy"]).bg_demand_bound_years
chk("D-recount", "静的検算", "PASS" if (a94 == 94 and a168 == 168 and (dbn[("A_NEGATIVE_M05", "N3")], dbn[("C_NEGATIVE_M05", "N3")], dbn[("C_BASE_1PCT", "N3")]) == (18, 0, 20)) else "FAIL", "Claude B12-12の固定成果から N3平時需要拘束18/0/20年、危機上振れ94年次、見かけ改善168年次を再利用して再確認", f"{a94}/{a168}")
chk("D-bases", "区別", "INFO", "三つの基準の区別: 自系列平時差（同政策の平時との差、危機の純損失）／共通SQ平時差（政策間の平時水準差を含む）／B11-5絶対水準差。N3の『上振れ』は自系列平時比、『見かけ改善』は B11-5比の危機差改善・平時低下・絶対水準未達の同時成立。いずれも静的算術", "")
rel = []
for p in POLS:
    for r in ROUTES:
        a = A[(A.route == r) & (A.policy == p) & (A.risk_case == "COMPOUND") & (A.year > 2026)]
        rel.append(dict(route=r, policy=p, crisis_years_demand_bound=int(a.demand_bound.sum()), crisis_years_shift_zero=int((a.shift_recalc <= Z).sum()), crisis_total_shift=a.shift_recalc.sum()))
wcsv(pd.DataFrame(rel), "Compound_Shift_by_Route_Policy.csv")

# ================= B12-14 引渡し資料 =================
cand = []
for (r, k, p), g in A[A.risk_case != "BACKGROUND"].groupby(["route", "risk_case", "policy"]):
    s = SUMd[(SUMd.route == r) & (SUMd.risk_case == k) & (SUMd.policy == p)].iloc[0]
    cand.append(dict(route=r, risk_case=k, policy=p, years=30, static_stall=int(s.stalled), stall_onset=s.stall_onset, years_funding_binding=int(s.years_funding_binding), room_zero_years=int(s.room_zero_years), backlog_2055_off=s.backlog_final,
                     candidate_class="必須(復旧停止系列)" if s.stalled else ("要確認(財政拘束年あり)" if s.years_funding_binding > 0 else "実行候補(他制約が主)")))
CAND = pd.DataFrame(cand); wcsv(CAND, "B12_14_Crisis_Candidate_Series.csv")
chk("E-cand", "引渡し", "INFO", "B12-14実行候補: 危機27系列×30年=810年次。静的区分（実行承認ではない）", CAND.candidate_class.value_counts().to_json(force_ascii=False))
bgchk = RC[RC.risk_case == "BACKGROUND"]; nbg = nat[nat.risk_case == "BACKGROUND"]
chk("E-peace", "引渡し", "PASS" if (len(bgchk) == 0 and nbg.work_units.fillna(0).abs().max() < 1e-12 and nbg.backlog_real_trn.fillna(0).abs().max() < 1e-12 and RS[RS.risk_case == "BACKGROUND"].total_issue.abs().max() < 1e-12 and RS.bg_on_equals_off.dropna().max() < 1e-9) else "FAIL",
    "平時9系列の再利用成立条件の静的確認: (i) B12-12平時は復旧施工・残工事の記録なし（Recovery.csvは危機810行のみ、ネイティブ平時もwork_units・残工事が0または欠測）、(ii) 発行式は実現公費の不足分のみ(復旧施工0なら発行0)、(iii) 固定B10-5で平時ONと平時OFFのGDP差が全9系列0。したがって平時はOFF結果の再利用が成立し得るが、B12-14で内部評価として一致を再確認すること", f"B10-5平時ON−OFF GDP差最大={RS.bg_on_equals_off.dropna().max():.3g}")
conn = [
 ("接続点1", "B10-4固定コード Finance.py: draw_limit/funded_patch/b104_integrated を B113_reallocation(B12系)のB10-3 solverへ適用（mode['b104_rules']={first 2028,last 2055,annual 4,total 40}）", "B12系エンジン(固定B11-4)は B10-4のRun/Finance/Settingsを取得済みだが有限調達ONは未起動(Fixed_Inputs additional_issue=False)。ONの起動は新規ネイティブ実行で、本Workでは行わない"),
 ("接続点2", "反復: 価格・資材アクセス・通常余地の更新→施工と追加発行の再計算(発行残差<1e-9)", "B12-12の内部VAT_OFF補助(必須内部評価)にもON接続を持たせるか、B12-14で方針決定"),
 ("接続点3", "会計: 追加分を中央普通勘定から控除し追加純発行へ戻す、利払いは翌年から既存条件付き金利、償還未モデル化", "債務・未充当・PBの読み方（B10-5の読み方）を継承。二重計上防止の回帰検査が必要"),
 ("接続点4", "B12-5/6所得・消費、B12-8/9/11投資判断、更新優先振替との相互作用", "復旧施工の増加は残工事・損壊・資本修復→供給能力→GDP→稼働率・所得ラグ→投資信号へ波及。独立の波及経路は新規実行まで未識別"),
 ("接続点5", "復旧停止系列の事前/事後の区別", "静的不足額（Static_Shortfall_Guide.csv）をONの発行額と同一視しない"),
]
wcsv(pd.DataFrame(conn, columns=["item", "connection", "caution"]), "B12_14_Connection_Conditions.csv")
reg = [
 ("OFF回帰", "有限追加発行OFFでB12-12固定結果と実バイト一致（主系列1,080年次）", "必須"), ("平時一致", "ON平時9系列が追加発行0かつOFF平時と一致", "必須"), ("上限検査", "年≦4・累計≦40・2028年前0・平時0（全36系列）", "必須"),
 ("会計恒等式", "普通発行=純発行−追加、利払いは翌年から、債務増分=純発行", "必須"), ("施工恒等式", "施工量≦min(必要,物理,労働,資材,資金上限(拡張後))、残工事・資本修復の整合", "必須"), ("収束", "発行残差<1e-9・施工残差<1e-9・全系列収束", "必須"),
 ("内部VAT_OFF補助", "ON接続時の補助計算(270行)の収束と一貫性（別計上）", "必須内部評価"), ("既存所見の維持", "B12-5 C5・B12-6 F3-1・B12-9 C8・B12-12報告丸め差を閉じない", "必須"),
 ("報告区分", "静的不足額とON結果の区別、ON=資金枠条件の診断（政策本文の改定や実際の資金調達能力を表さない）", "必須"),
]
wcsv(pd.DataFrame(reg, columns=["check", "content", "kind"]), "B12_14_Regression_Checks.csv")
# UI補完用CSV
uis = []
RT2 = RT.rename(columns={"risk": "risk_case"})
for r in ROUTES:
    for k in RISKS:
        for p in POLS:
            s = SUMd[(SUMd.route == r) & (SUMd.risk_case == k) & (SUMd.policy == p)]; c = CS[(CS.route == r) & (CS.risk == k) & (CS.policy == p)]; t = RT2[(RT2.route == r) & (RT2.risk_case == k) & (RT2.policy == p)].iloc[0]
            b = S[(S.route == r) & (S.risk_case == k) & (S.policy == p)].iloc[0]
            uis.append(dict(route=r, risk_case=k, policy=p, recovery_stalled=(int(s.stalled.iloc[0]) if len(s) else None), stall_onset_year=(s.stall_onset.iloc[0] if len(s) else None), peacetime_demand_bound_years=int(PC[(PC.route == r) & (PC.policy == p)].bg_demand_bound_years.iloc[0]), years_demand_bound_own=int(b.years_demand_bound),
                            loss_supply_supply=(c["危機:供給拘束/平時:供給拘束"].iloc[0] if len(c) else None), loss_supply_bgdemand=(c["危機:供給拘束/平時:需要拘束"].iloc[0] if len(c) else None), loss_demand_supply=(c["危機:需要拘束/平時:供給拘束"].iloc[0] if len(c) else None), loss_demand_demand=(c["危機:需要拘束/平時:需要拘束"].iloc[0] if len(c) else None),
                            above_own_years=int(t.above_own), apparent_improvement_years=int(t.apparent_years), allocation_shift_total=b.total_shift, allocation_active_years=int(b.active_years), years_increment_le0=int(b.years_increment_le0)))
wcsv(pd.DataFrame(uis), "B12_14_UI_Supplement_Candidate.csv")
defs = [
 ("recovery_stalled", "0/1", "施工量0のまま以後再開せず残工事が残る（Recovery_Stall_Summary.csv）", "Recovery.csv work_units, backlog"), ("stall_onset_year", "年", "停止の最初の年", "同上"),
 ("peacetime_demand_bound_years", "年数(0-29)", "同政策・同経路の平時で希望需要<供給能力の年数", "Annual.csv desired/supply_potential"), ("years_demand_bound_own", "年数", "当該系列（危機含む）の需要拘束年数", "同上"),
 ("loss_supply_supply 他3列", "実質兆円", "累積GDP自系列平時差の4区分（危機/平時の供給・需要拘束）。合計=累積差。静的算術で動学的寄与ではない", "Claude B12-12 Cause_Decomposition_Summary.csv"),
 ("above_own_years", "年数", "危機GDPが自系列平時を上回る年数(>1e-9)", "Series_Summary"), ("apparent_improvement_years", "年数", "B11-5比で危機差改善・平時水準低下・絶対水準未達が同時成立", "Series_Summary"),
 ("allocation_shift_total", "実質兆円", "更新優先振替の年次合計（増やすこと自体は目的でない）", "Investment.csv allocation_transfer"), ("allocation_active_years", "年数", "振替≧0.05の年数", "Allocation_Binding_Summary.csv"), ("years_increment_le0", "年数", "消費増分≦0で供与可能額が0となった年数", "同上"),
]
wcsv(pd.DataFrame(defs, columns=["item", "unit", "definition", "source"]), "B12_14_UI_Item_Definitions.csv")
chk("F-limits", "未検証/識別不能", "未検証", "新版ON（B12系エンジン+有限追加発行）での発行額・復旧効果・GDP/財政帰結、N3振替の増減が資本・GDPに与える動学的効果、受注実測、資金源閉鎖、旧需要コア、FのVAT補助効果の分離は本Workでは識別不能・未検証（新規ネイティブ・感度・反実仮想を行わない）", "")
chk("F-hold", "維持", "INFO", "RP-023/M19–25 HOLD、RP-024 PENDING、M20固定基準・名目アンカーHOLD、N/C3対象外、R4繰延、B12-7課税ベース改定留保、B12-5 C5・B12-6 F3-1・B12-9 C8・B12-12報告丸め差は非Close。GDP増加・振替増加を採否基準にしない", "")
C = pd.DataFrame(rows); wcsv(C, "Checks.csv"); print(C.groupby(["kind", "status"]).size()); print("FAIL:", list(C[C.status == "FAIL"].id))
