"""B12-10 資本・労働制約の識別と投資判断の構造精査（静的診断。新規ネイティブ実計算0件）。
使い方: python3 -I Check10.py <入力ルート> <出力ディレクトリ>
入力ルート配下のリンク: T9(B12-9固定成果の原本) C9(Claude B12-9検算の固定成果) 
入力は固定Commitの原本のみ（B12-9 ON/OFF の Annual_BASE ネイティブ台帳、Cases.json、Claude B12-9の Results）。ランナー・アナライザーは実行も読込もしない。
事前宣言: 恒等式・逆算の往復 1e-9(比)・1e-6(水準)。必要資本・必要労働の逆算は『相手を現状固定した条件付き算術』であり因果識別でない。
参考帯(K/必要資本: 1.00,1.05,1.10,1.25)は静的比較のためだけに事前宣言した参考値で、採用・較正でない。連続値を主に示す。"""
import sys, os, json, hashlib
import numpy as np, pandas as pd

ROOT, OUT = sys.argv[1], sys.argv[2]
P = lambda *a: os.path.join(ROOT, *a)
os.makedirs(OUT, exist_ok=True)
LV, IX = 1e-6, 1e-9
POLS = ("SQ", "F", "N3"); YRS = list(range(2026, 2056))
CAPSH, DELTA, K0S = 0.2576219467189541, 0.07790225103535901, 2.8387741187228124
KE, LE = .35, .65; K0 = 580. * K0S
BANDS = [1.00, 1.05, 1.10, 1.25]
rows = []
def chk(cid, kind, status, desc, detail=""): rows.append(dict(id=cid, kind=kind, status=status, desc=desc, detail=detail))
def ok(cid, kind, val, tol, desc, extra=""): chk(cid, kind, "PASS" if val <= tol else "FAIL", desc, f"max={val:.3g} tol={tol:g} {extra}".strip())
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def wcsv(df, n): df.to_csv(os.path.join(OUT, n), index=False)

# ===== 入力照合（固定原本の自己照合）=====
man9 = pd.read_csv(P("T9", "Manifest.csv")).set_index("path")
used = ["ON_Native_Annual_BASE.csv", "OFF_Native_Annual_BASE.csv", "Cases.json", "Static_AB_D.csv", "Period_Summary.csv", "Investment_Formation.csv"]
bad = [f for f in used if sha(P("T9", f)) != man9.sha256[f] or os.path.getsize(P("T9", f)) != man9.bytes[f]]
chk("I-T9", "既存再現成果の再利用（自己照合）", "PASS" if not bad else "FAIL", "使用したB12-9固定原本6件のSHA-256・サイズをB12-9 Manifestと実バイト照合（新規取得原本の自己照合）", f"不一致={bad}")
manC = pd.read_csv(P("C9", "Manifest.csv")).set_index("path")
usedC = ["Results/Capital_Balance_vs_Cumulative_Shortfall.csv", "Results/Cumulative_Shortfall_Recount.csv", "Results/Year_Decomposition_ON_minus_OFF.csv", "Results/N3_Split.csv", "Results/Checks.csv"]
badC = [f for f in usedC if sha(P("C9", f)) != manC.sha256[f] or os.path.getsize(P("C9", f)) != manC.bytes[f]]
chk("I-C9", "既存再現成果の再利用（自己照合）", "PASS" if not badC else "FAIL", "再利用したClaude B12-9検算の結果CSV5件をClaude B12-9 Manifestと実バイト照合", f"不一致={badC}")
cs = json.load(open(P("T9", "Cases.json")))["B113_reallocation"]
ok("I-const", "独立", max(abs(cs["k"] - K0S), abs(cs["delta"] - DELTA), abs(cs["cap"] - CAPSH)), 0, "定数（K0係数・減耗率・資金枠係数）が固定Cases.jsonと一致")
RAW = {m: pd.read_csv(P("T9", f"{m}_Native_Annual_BASE.csv")) for m in ("ON", "OFF")}
def R(m, p): return RAW[m][RAW[m].policy == p].sort_values("year").set_index("year")

# ===== P1: 資本・労働の条件付き必要量と会計寄与 =====
D1 = []; mid = {"cap": 0., "rt": 0., "log": 0., "rtL": 0.}
for p in POLS:
    for m in ("OFF", "ON"):
        r = R(m, p)
        for y in YRS:
            K = r.b5_b10_capital_open[y] - r.b5_b10_damage[y]; L = r.b5_b10_labor_index[y]; tech = r.b5_b10_technology[y]; dis = r.b5_b10_disruption[y]
            Y, D, cap = r.real_gdp_trn[y], r.desired_real_trn[y], r.supply_potential_real_trn[y]
            base_lab = 580. * tech * dis * L ** LE                # 資本係数=1のときの供給
            capf = (K / K0) ** KE
            mid["cap"] = max(mid["cap"], abs(cap - base_lab * capf))
            Kreq_Y = K0 * (Y / base_lab) ** (1 / KE); Kreq_D = K0 * (D / base_lab) ** (1 / KE)
            mid["rt"] = max(mid["rt"], abs(base_lab * (Kreq_Y / K0) ** KE - Y) / 580, abs(base_lab * (Kreq_D / K0) ** KE - D) / 580)
            base_cap = 580. * tech * dis * capf
            Lreq_D = (D / base_cap) ** (1 / LE); Lreq_Y = (Y / base_cap) ** (1 / LE)
            mid["rtL"] = max(mid["rtL"], abs(base_cap * Lreq_D ** LE - D) / 580)
            lg = dict(capital=KE * np.log(capf ** (1 / KE)), labor=LE * np.log(L), tech=np.log(tech), disruption=np.log(dis))
            mid["log"] = max(mid["log"], abs(np.log(cap / 580.) - sum(lg.values())))
            frame = r.b5_b10_ordinary_finance[y]; wear = r.b5_b10_depreciation[y]
            D1.append(dict(policy=p, version=m, year=y, binding=("ANCHOR" if y == 2026 else "DEMAND" if D < cap else "SUPPLY"), Y=Y, D=D, cap=cap, K_eff=K, labor_index=L, tech=tech,
                           log_cap_capital=lg["capital"], log_cap_labor=lg["labor"], log_cap_tech=lg["tech"], log_cap_disruption=lg["disruption"],
                           Kreq_output=Kreq_Y, Kreq_desired=Kreq_D, K_over_Kreq_output=K / Kreq_Y, K_over_Kreq_desired=K / Kreq_D,
                           dK_to_meet_desired=max(0., Kreq_D - K), dK_over_K=max(0., Kreq_D / K - 1.), Lreq_desired_index=Lreq_D, L_over_Lreq_desired=L / Lreq_D, dL_over_L_to_meet_desired=max(0., Lreq_D / L - 1.),
                           frame=frame, wear=wear, frame_minus_wear=frame - wear, years_of_frame_for_dK=(max(0., Kreq_D - K) / frame) if frame > 0 else np.nan, mpk_gross=KE * cap / K))
D1 = pd.DataFrame(D1); wcsv(D1, "Annual_Capital_Labor_Diagnostic.csv")
ok("P1-cap", "独立", mid["cap"], LV, "供給能力＝580×技術×攪乱×((期首資本−損傷)/K0)^0.35×労働指数^0.65（OFF・ON×3政策×30年=180年次）")
ok("P1-inv-K", "独立", mid["rt"], IX * 10, "必要資本の逆算の往復: 逆算した必要資本で順算すると実産出・希望需要に戻る（現労働・技術固定の条件付き算術）")
ok("P1-inv-L", "独立", mid["rtL"], IX * 10, "必要労働指数の逆算の往復（現資本・技術固定の条件付き算術）")
ok("P1-log", "独立", mid["log"], IX * 10, "供給能力の対数＝資本・労働・技術・攪乱の寄与の和（会計恒等式。対数寄与は会計であり因果でない）")
chk("P1-nature", "INFO", "INFO", "識別限界: 必要資本と必要労働は互いに相手を現状固定した条件付き算術であり、二者択一の代替であって『どちらが真のボトルネックか』の分解ではない。労働指数は外生で投資判断の対象でなく、同一の超過は資本でも労働でも（理論上）解消でき、モデル内で観測できるのは資本側の変更経路のみ。よって資本不足／労働不足の割合は識別不能として確定しない", "")
g = D1[(D1.year == 2055)].set_index(["policy", "version"])
chk("P1-2055", "INFO", "INFO", "2055年: 対数寄与（資本／労働）と、希望需要を満たすための条件付き必要資本増・必要労働増（%）。供給拘束(SQ・F)で必要資本増は数%、必要労働増は約それの1/0.65×0.35≒0.54倍の比", "; ".join(f"{p}-{m}: 寄与 資本{g.log_cap_capital[(p,m)]:+.4f} 労働{g.log_cap_labor[(p,m)]:+.4f} / 必要ΔK/K={g.dK_over_K[(p,m)]:.4f} 必要ΔL/L={g.dL_over_L_to_meet_desired[(p,m)]:.4f}" for p in POLS for m in ("OFF", "ON")))
sp = D1[(D1.version == "ON") & (D1.binding == "SUPPLY") & (D1.policy != "N3")]
chk("P1-feas", "INFO", "INFO", "静的な到達可能性: 希望需要に届くための必要資本増を、その年の資金枠に対する年数（=必要ΔK/枠）で表す。1年で届く規模か、複数年か（SQ・F ON 供給拘束年）。投資→資本→翌年需要の更新（希望需要自身の増加）を含まないため動学の到達可能性ではない",
    f"必要ΔK/枠 の範囲 {sp.years_of_frame_for_dK.min():.3f}〜{sp.years_of_frame_for_dK.max():.3f}年分 中央値 {sp.years_of_frame_for_dK.median():.3f}")
dm = D1[(D1.version == "ON") & (D1.binding == "DEMAND")]
chk("P1-N3", "INFO", "INFO", "N3(ON)需要拘束: 現産出に対する資本充足度 K/必要資本(産出) と、希望需要に対するもの。需要拘束下では希望需要＝産出で両者は一致。値は1超（資本が現産出に必要な量を上回る、条件付き算術）", f"{dm[dm.policy=='N3'].K_over_Kreq_output.min():.4f}〜{dm[dm.policy=='N3'].K_over_Kreq_output.max():.4f}")

# ===== P2: 未充足需要の構成と追加投資の自己誘発（静的） =====
D2 = []; mclose = 0.
for p in POLS:
    rn, rf = R("ON", p), R("OFF", p)
    for y in YRS[1:]:
        row = dict(policy=p, year=y)
        for m, r in (("ON", rn), ("OFF", rf)):
            D, Y, cap = r.desired_real_trn[y], r.real_gdp_trn[y], r.supply_potential_real_trn[y]
            inv_o = r.b5_b10_available_orders[y]; cons = r.consumption_real_trn[y]
            row.update({f"{m}_D": D, f"{m}_Y": Y, f"{m}_cap": cap, f"{m}_excess_D_minus_cap": max(0., D - cap), f"{m}_unmet_u": (1 - Y / D) if (D > Y and Y >= cap) else 0.,
                        f"{m}_invest_orders": inv_o, f"{m}_ordinary_identifiable": r.b5_b10_ordinary_identifiable_orders[y], f"{m}_policy_net_pos": max(0., r.b5_b10_policy_net_orders[y]), f"{m}_cons_realized": cons,
                        f"{m}_other_residual": D - inv_o - cons, f"{m}_invest_share_of_D": inv_o / D})
        row.update(dD=row["ON_D"] - row["OFF_D"], dInvest=row["ON_invest_orders"] - row["OFF_invest_orders"], dCons=row["ON_cons_realized"] - row["OFF_cons_realized"], dOther=row["ON_other_residual"] - row["OFF_other_residual"], dCap=row["ON_cap"] - row["OFF_cap"])
        mclose = max(mclose, abs(row["dD"] - row["dInvest"] - row["dCons"] - row["dOther"]))
        row["dD_minus_dCap"] = row["dD"] - row["dCap"]
        row["self_induced_share_of_dD"] = row["dInvest"] / row["dD"] if abs(row["dD"]) > 1e-9 else np.nan
        # 投資需要の増加分を除いた超過（ON−OFFの台帳差を引く静的差引き。動学反実仮想ではない）
        row["ON_excess_ex_dInvest"] = max(0., row["ON_excess_D_minus_cap"] - row["dInvest"]) if row["ON_excess_D_minus_cap"] > 0 else 0.
        D2.append(row)
D2 = pd.DataFrame(D2); wcsv(D2, "Annual_Demand_Composition_and_SelfInduction.csv")
ok("P2-close", "独立", mclose, LV, "希望需要差ΔD＝投資受注差＋実現消費差＋その他残差差（定義上の閉合。『その他残差』は希望需要−投資受注−実現消費で、旧コア内包・政府購入等を含み未識別）")
for p in POLS:
    s = D2[D2.policy == p].set_index("year")
    x = s.loc[2055]
    pass
sq = D2[D2.policy == "SQ"].set_index("year"); fq = D2[D2.policy == "F"].set_index("year"); n3 = D2[D2.policy == "N3"].set_index("year")
chk("P2-self", "INFO", "INFO", "追加投資の自己誘発（固定ON/OFF二つの実行結果の台帳差。反実仮想ではない）: 2055年のΔ希望需要に対する投資受注差の比と、ΔD−ΔCap。比が1前後でΔD>ΔCapなら、追加の希望需要は主として追加投資の受注で、追加の供給能力を上回る",
    "; ".join(f"{p}: ΔD={D2[D2.policy==p].set_index('year').dD[2055]:.4f} Δ投資受注={D2[D2.policy==p].set_index('year').dInvest[2055]:.4f} Δ消費={D2[D2.policy==p].set_index('year').dCons[2055]:.4f} Δその他={D2[D2.policy==p].set_index('year').dOther[2055]:.4f} ΔCap={D2[D2.policy==p].set_index('year').dCap[2055]:.4f}" for p in POLS))
# 時間差の追跡: 累積
lag = []
for p in POLS:
    s = D2[D2.policy == p].set_index("year")
    for y in YRS[1:]:
        lag.append(dict(policy=p, year=y, dInvest=s.dInvest[y], dD=s.dD[y], dCap=s.dCap[y], cum_dInvest=s.dInvest[:y].sum(), dD_minus_dCap=s.dD_minus_dCap[y]))
LG = pd.DataFrame(lag); wcsv(LG, "Investment_Induced_Demand_vs_Capacity_Lag.csv")
cr = []
for p in POLS:
    s = LG[LG.policy == p].set_index("year")
    pos = s[s.dD_minus_dCap > 0]; cr.append(f"{p}: ΔD>ΔCapの年数={len(pos)}/29 初年={pos.index.min() if len(pos) else None}")
    # 初年に追加投資を受注した年と、供給能力差が正になる年の差
chk("P2-lag", "INFO", "INFO", "時間差: 投資受注は当年の希望需要に入り、同額が期末資本に入って翌年以降の供給能力に効く（資本式・能力式の再計算で確認済みの構造）。年次の ΔD−ΔCap>0 の年数を記録。拡張投資の判断（B）は希望需要超過を見て投資し、その投資がさらに希望需要を増やすループが構造上存在する", "; ".join(cr))
inc = {}
for p in POLS:
    s = D2[D2.policy == p].set_index("year")
    inc[p] = (int((s.ON_excess_D_minus_cap > 1e-9).sum()), int((s.ON_excess_ex_dInvest > 1e-9).sum()), int((s.OFF_excess_D_minus_cap > 1e-9).sum()), s.ON_excess_D_minus_cap.sum(), s.ON_excess_ex_dInvest.sum(), s.OFF_excess_D_minus_cap.sum())
chk("P2-exclude", "INFO", "INFO", "『投資需要を除外する案』の静的比較: 超過(D−能力>0)の年数と合計、及び追加投資受注差ΔInvestを除いた超過の年数と合計（ON）、OFFの超過。除外すると超過は縮むが（年数・合計を並記）消えきらず、投資受注は希望需要の正当な構成要素でもあり、除外は『自前の投資受注では拡張を誘発しない』という仮定を置く（成立条件=投資受注と他需要が分離識別できること。現台帳の『その他残差』は未識別）。副作用: 真の外生需要超過（消費・政策受注）まで過小評価し得る",
    "; ".join(f"{p}: ON超過年数{v[0]} ΔInvest除外後年数{v[1]} OFF超過年数{v[2]}; 合計 ON{v[3]:.3f} 除外後{v[4]:.3f} OFF{v[5]:.3f}" for p, v in inc.items()))
# 資本で解消可能な超過に限定する案
cl = []
for p in POLS:
    d = D1[(D1.policy == p) & (D1.version == "ON")].set_index("year"); s = D2[D2.policy == p].set_index("year")
    for y in YRS[1:]:
        E = s.ON_excess_D_minus_cap[y]
        if E <= 1e-9: continue
        one_year_gain = d.mpk_gross[y] * max(0., d.frame[y] - d.wear[y])   # 枠内の1年の純追加投資の1次の能力増
        cl.append(dict(policy=p, year=y, excess=E, dK_needed=d.dK_to_meet_desired[y], dK_needed_over_frame=d.years_of_frame_for_dK[y], first_order_gain_one_year_net_frame=one_year_gain, gain_over_excess=one_year_gain / E, dL_over_L_needed=d.dL_over_L_to_meet_desired[y]))
CL = pd.DataFrame(cl); wcsv(CL, "Capital_Addressable_Excess_Static.csv")
chk("P2-addressable", "INFO", "INFO", "『資本で解消可能な超過に限定する案』の静的比較: 超過年の 1年分の枠内純追加投資(枠−減耗)の1次の能力増/超過 の中央値。1未満なら1年では解消できず複数年かかる。しかも追加投資自身が希望需要を増やす（P2-self）ため、解消可能性は静的には示せるが動学では閉じない。成立条件: 労働を外生固定とみなし資本のみで解消するという前提、追加受注の内生増加の扱い、限界資本生産性の関数形依存。副作用: 労働制約由来の超過を拡張根拠から外すが、労働制約は識別不能のまま",
    "; ".join(f"{p}: n={len(CL[CL.policy==p])} 中央値={CL[CL.policy==p].gain_over_excess.median():.4f}" for p in POLS if len(CL[CL.policy==p])))
chk("P2-unknown", "INFO", "INFO", "維持: 受注実測なし、資金源未閉鎖、旧需要コア内包項・『その他残差』は未識別。希望需要は受注代理であり、台帳固定の差引き（ON−OFF差・除外後超過）は動学反実仮想でない", "")

# ===== P3: A停止条件と資本充足度・減耗・形成・残高 =====
D3 = []
for p in POLS:
    r = R("ON", p); d = D1[(D1.policy == p) & (D1.version == "ON")].set_index("year")
    for y in YRS[1:]:
        wear = r.b5_b10_depreciation[y]; form = r.b5_b10_formation[y]
        prior_bound = int(r.b5_b10_b129_prior_demand_bound[y]); frame = r.b5_b10_ordinary_finance[y]; neutral = .9 * frame
        pot = max(0., min(frame, r.b5_b10_b129_prior_wear[y]) - neutral)
        k_prev = d.K_over_Kreq_output.get(y - 1, np.nan)
        D3.append(dict(policy=p, year=y, A_stopped=prior_bound, K_over_Kreq_output=d.K_over_Kreq_output[y], K_over_Kreq_output_prev=k_prev, wear=wear, formation=form, net_formation=form - wear, shortfall=max(0., wear - form), surplus=max(0., form - wear),
                       K_open=r.b5_b10_capital_open[y], A_uplift_obs=r.b5_b10_b129_uplift[y], A_uplift_if_not_stopped_static=pot if prior_bound else 0.,
                       band=("<=1.00" if k_prev <= 1.0 else "1.00-1.05" if k_prev <= 1.05 else "1.05-1.10" if k_prev <= 1.10 else "1.10-1.25" if k_prev <= 1.25 else ">1.25") if k_prev == k_prev else "n/a"))
D3 = pd.DataFrame(D3); wcsv(D3, "Annual_A_Stop_vs_Capital_Sufficiency.csv")
bs = D3[D3.A_stopped == 1].groupby(["policy", "band"]).agg(years=("year", "count"), static_A_if_not_stopped=("A_uplift_if_not_stopped_static", "sum"), shortfall=("shortfall", "sum"), mean_K_over_Kreq=("K_over_Kreq_output_prev", "mean")).reset_index()
wcsv(bs, "A_Stop_Reference_Band_Static.csv")
chk("P3-band", "INFO", "INFO", "A停止年(N3、前年需要拘束)を、前年の資本充足度 K/必要資本(産出) の参考帯（事前宣言の静的比較用、採用でない）別に集計: 年数・停止していなければ付いた静的引上げ額・不足額。連続値は Annual_A_Stop_vs_Capital_Sufficiency.csv", bs.round(3).to_json(orient="records", force_ascii=False))
n3d = D3[D3.policy == "N3"]
corr = n3d[n3d.A_stopped == 1][["K_over_Kreq_output_prev", "shortfall"]].corr(method="spearman").iloc[0, 1]
chk("P3-corr", "INFO", "INFO", "N3(A停止年)で、前年資本充足度と当年全体不足のSpearman順位相関。方向は関連の記述であり因果でない", f"rho={corr:.4f} (n={len(n3d[n3d.A_stopped==1])})")
cb = pd.read_csv(P("C9", "Results", "Capital_Balance_vs_Cumulative_Shortfall.csv")).set_index(["policy", "version"])
N3on = cb.loc[("N3", "ON")]; N3off = cb.loc[("N3", "OFF")]
ok("P3-reuse", "独立", abs(float(n3d.shortfall.sum()) - N3on.sum_shortfall) + abs(float(n3d.surplus.sum()) - N3on.sum_surplus) + abs(R("ON", "N3").b5_b10_capital_close[2055] - N3on.K2055), LV, "N3の累積不足増と残高増の両立（Claude B12-9検算D3/D4）を、本検算の独立集計で再確認: ON累積不足202.8241・余剰56.5161・K2055=1500.1810と一致（既存検算の再利用）")
chk("P3-shrink", "INFO", "INFO", "更新不足と設備縮小の整合可能性（別掲、断定しない）: N3 ON 需要拘束21年で K/必要資本(産出)>1 かつ 全形成<減耗の年は、モデル内では現産出に対し資本が過剰な状態への収束と整合し得る。ただし廃棄・過剰設備の実測はなく、実際の廃棄・過剰設備は断定しない。旧不足指標（全形成<減耗）は維持し、別掲として並記",
    f"N3需要拘束で K/Kreq>1 かつ形成<減耗の年数={(n3d[(n3d.K_over_Kreq_output>1)&(n3d.shortfall>1e-9)&(n3d.A_stopped==1)]).shape[0]} / 需要拘束後(A停止)年数={int(n3d.A_stopped.sum())}; 旧指標の不足年数(全期間)={(n3d.shortfall>1e-9).sum()} 累積={n3d.shortfall.sum():.4f}")
ssd = D3[D3.policy != "N3"]
chk("P3-SQF", "INFO", "INFO", "SQ・F(ON)の全形成<減耗の年と資本充足度: 供給拘束下で K/必要資本(産出)=1（産出＝能力で資本は産出に必要な量に等しい）であり、不足の意味は充足度から判別できない（供給拘束では必要資本＝実資本の定義的一致）。この点でK/必要資本は需要拘束期にのみ過剰/充足の情報を持つ", f"供給拘束年の K/Kreq(産出) の範囲 {D1[(D1.version=='ON')&(D1.binding=='SUPPLY')].K_over_Kreq_output.min():.4f}〜{D1[(D1.version=='ON')&(D1.binding=='SUPPLY')].K_over_Kreq_output.max():.4f}")

# ===== P4: 希望＝資金枠への張り付き段階の年次分解 =====
D4 = []
for p in POLS:
    for m in ("OFF", "ON"):
        r = R(m, p)
        for y in YRS[1:]:
            frame = r.b5_b10_ordinary_finance[y]; neutral = .9 * frame; wanted = r.b5_b10_ordinary_wanted[y]
            up = r.b5_b10_b129_uplift[y] if m == "ON" else 0.; add = r.b5_b10_b129_expansion[y] if m == "ON" else 0.; ded = r.b5_b10_b129_deduction[y] if m == "ON" else frame * min(.35, 2 * r.b5_b10_prevailing_weakness[y])
            if m == "OFF": add = frame * min(.10, 2 * r.b5_b10_prevailing_expansion[y]); 
            lvl = r.b5_b10_b129_level[y] if m == "ON" else 0.; wear_prev = r.b5_b10_b129_prior_wear[y] if m == "ON" else np.nan
            at = abs(wanted - frame) < 1e-9
            if m == "OFF": cls = "枠到達(旧仕様)" if at else "未到達"
            elif not at: cls = "未到達"
            elif up > 1e-9 and add > 1e-9: cls = "A+B"
            elif up > 1e-9: cls = "Aのみ"
            elif 2 * lvl >= .10 - 1e-12: cls = "Bのみ(飽和)"
            else: cls = "Bのみ(未飽和)"
            auth = r.b5_b10_ordinary_authorized[y]; dr = r.b5_b10_delivery_ratio[y]; deliv = r.b5_b10_ordinary_preallocation_delivered[y]
            D4.append(dict(policy=p, version=m, year=y, frame=frame, neutral=neutral, uplift=up, expansion=add, deduction=ded, wanted=wanted, wanted_over_frame=wanted / frame, authorized=auth, auth_minus_wanted=auth - wanted, delivery_ratio=dr, ordinary_delivered=deliv, delivered_over_frame=deliv / frame, formation=r.b5_b10_formation[y], formation_over_frame=r.b5_b10_formation[y] / frame,
                           frame_over_prior_gdp=frame / r.real_gdp_trn[y - 1], frame_minus_wear=frame - r.b5_b10_depreciation[y], pin_class=cls))
D4 = pd.DataFrame(D4); wcsv(D4, "Annual_Frame_Pinning_Stage_Decomposition.csv")
ok("P4-frame", "独立", float((D4.frame_over_prior_gdp - CAPSH).abs().max()), IX * 10, "資金枠＝0.2576219×前年実質GDP（OFF・ON×3政策×29年）。枠は前年GDPの一定割合で、必要資本・減耗・受注のいずれにも連動しない")
ok("P4-bound", "独立", float(max(0., (D4.wanted - D4.frame).max())), 1e-9, "希望≦枠（構造上の上限）。全180年次で希望が枠を超えない")
ok("P4-auth", "独立", float(D4.auth_minus_wanted.abs().max()), 1e-9, "決裁＝希望（資金上限=枠で、希望≦枠のため決裁段階で削られない）")
pc = D4[D4.version == "ON"].groupby(["policy", "pin_class"]).size().unstack(fill_value=0)
chk("P4-class", "INFO", "INFO", "ON 29年の希望の分類（枠到達の経路）。『A+B』『Aのみ』『Bのみ(飽和／未飽和)』『未到達』の年数。枠到達はどの段階で起きるか: 希望式の段階（中立0.90＋引上げ＋拡張がちょうど枠＝1.00に収まる設計）で、決裁段階は削らない", pc.to_json(force_ascii=False))
dv = D4[(D4.version == "ON")]
chk("P4-down", "INFO", "INFO", "枠到達後の下流: 決裁＝希望。通常識別受注の納入は納入比（供給拘束で<1、需要拘束で=1）で枠に対する割合が下がり、全形成/枠 は更新優先振替・政策純受注で補正される。ON 全29年の 納入/枠 と 形成/枠 の範囲",
    "; ".join(f"{p}: 納入/枠 {dv[(dv.policy==p)].delivered_over_frame.min():.3f}〜{dv[(dv.policy==p)].delivered_over_frame.max():.3f} 形成/枠 {dv[(dv.policy==p)].formation_over_frame.min():.3f}〜{dv[(dv.policy==p)].formation_over_frame.max():.3f}" for p in POLS))
chk("P4-cause", "INFO", "INFO", "枠が実質的な投資目標となる原因（静的な構造の列挙、因果識別でない）: (1)希望は枠を上限とする式で、中立0.90＋拡張上限0.10＝1.00、Aの上限min(枠,減耗)も枠以下。(2)AとBの引上げ合計が余地(枠−中立)を埋めるとき希望＝枠。(3)Bは信号2倍で0.05超で飽和（水準が0.05〜0.08程度の持続超過で達する）、Aは前年減耗＞中立で発動。(4)決裁は希望をそのまま通す。(5)必要資本・減耗・受注から枠を決める経路が無く、枠は前年GDPの0.2576倍の固定比率。(6)資金実在の証拠ではない（資金源未閉鎖）。よって枠＝目標となるのは設計上の帰結で、需要・資本不足を推定した結果ではない", "")
sat = D4[(D4.version == "ON") & (D4.pin_class == "Bのみ(未飽和)")]
chk("P4-sat", "INFO", "INFO", "『Bのみ(未飽和)』で枠に到達する年: 余地(枠−中立−A)が小さい年や、2×水準で0.10未満でも余地を満たす年。件数のみ記録", f"{len(sat)}")

# ===== まとめ（再利用・件数） =====
chk("N0", "INFO", "INFO", "新規ネイティブ実計算0件・モデル改修0件・全系列再計算0件・UI更新0件。本検算の算出はB12-9固定ON/OFFの既存ネイティブ台帳(Annual_BASE)からの静的算術のみ（ON−OFFの差は固定の二つの実行結果の台帳差で、動学反実仮想ではない）", "")
chk("L1", "未検証", "未検証", "資本・労働制約の動学的識別（労働を可変にした場合、A単独・B単独、資本充足度を基準にした判断の動学効果）は新規実計算を行わないため未検証", "")
chk("Z1", "INFO", "INFO", "区分: 識別不能=資本不足と労働不足の割合、受注実測、『その他残差』の構成、旧需要コア、資金源、合理的更新と廃棄の区別、FのVAT補助効果。設計課題=Aの需要拘束停止、Bの未充足定義に追加投資の自己受注が含まれること、枠が上限かつ目標として働くこと。較正課題=0.90、0.10、係数2、窓、ラグ。既存仕様=枠係数、納入比等", "")
chk("H1", "INFO", "INFO", "既存所見の維持: B12-5 C5、B12-6 F3-1、B12-9 C8（資本寄与係数の報告転記差）は非Close。RP-023/M19–25 HOLD、RP-024 PENDING、M20固定基準・名目アンカーHOLD、N/C3対象外、R4繰延、B12-7課税ベース改定留保、FのVAT補助効果の未識別を維持。GDPの増加は採否基準にしない", "")
c = pd.DataFrame(rows); wcsv(c, "Checks.csv")
print(c.groupby(["kind", "status"]).size()); print("FAIL:", list(c[c.status == "FAIL"].id)); print("INFO:", int((c.status == "INFO").sum()))
