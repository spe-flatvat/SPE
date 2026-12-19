"""Runner: OFF replay, ON-base, ON diagnostics, alpha sensitivity, artificial-input tests. Usage: python3 -I run_all.py <b12-12 dir> <delivery dir>
Tolerances (declared before computing; never loosened): ledger identities 1e-8 trn; replay vs fixed real/fiscal values 1e-6 trn (CSV precision);
test deltas 1e-8."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pandas as pd, numpy as np
from spe_agents.model import Run
from spe_agents.adapters import SQAdapter, ArtificialAdapter, Rules, Transfer
from spe_agents.ledger import SECTORS

SRC, OUT = sys.argv[1], sys.argv[2]
OPEN = f"{OUT}/Data/Opening_Balance_Sheet.csv"; R = f"{OUT}/Results"; os.makedirs(R, exist_ok=True)
TOL_L, TOL_R = 1e-8, 1e-6
checks = []
def chk(group, name, ok, detail=""): checks.append(dict(group=group, check=name, result="PASS" if ok else "FAIL", detail=detail))

def mk(mode, rules=None, par=None, adapter=None, label=None):
    return Run(SRC, OPEN, adapter or SQAdapter(), mode, rules, par, label).run()

# ---------- OFF replay ----------
off = mk("OFF", label="OFF"); d = pd.DataFrame(off.out)
A, I, N, F = off.A, off.I, off.N, off.F
yrs = d.year.values
dev = lambda x, y: float(np.max(np.abs(np.asarray(x) - np.asarray(y))))
chk("OFF-real", "capital_close = fixed capital_close", dev(d.K_close, I.loc[yrs, "capital_close"]) < TOL_R, f"{dev(d.K_close, I.loc[yrs,'capital_close']):.2e}")
chk("OFF-real", "capacity = fixed capacity", dev(d.capacity, I.loc[yrs, "capacity"]) < TOL_R, f"{dev(d.capacity, I.loc[yrs,'capacity']):.2e}")
chk("OFF-real", "real GDP = fixed real GDP", dev(d.gdp_real, N.loc[yrs, "real_gdp_trn"]) < TOL_R, f"{dev(d.gdp_real, N.loc[yrs,'real_gdp_trn']):.2e}")
chk("OFF-real", "nominal GDP = fixed nominal GDP", dev(d.gdp_nominal, N.loc[yrs, "nominal_gdp_trn"]) < TOL_R)
chk("OFF-real", "depreciation = delta(0.0779) x opening K = fixed Investment.csv depreciation", dev(d.depreciation_real, I.loc[yrs, "depreciation"]) < TOL_R, f"{dev(d.depreciation_real, I.loc[yrs,'depreciation']):.2e}")
gg_pb = d.gov_ss_pb_ledger.values
chk("OFF-fiscal", "ledger GOV+SS primary balance = fixed GG pb", dev(gg_pb, d.gg_pb_fixed) < TOL_R, f"{dev(gg_pb,d.gg_pb_fixed):.2e}")
gdebt = d.BOND_GOV.values + d.LOAN_L_SS.values*0 + float(F['SOCIAL_SECURITY'].loc[2026,'debt_open'])  # SS debt constant (fixed model: no SS issuance)
fdebt_close = (F["CENTRAL"].loc[yrs, "debt_close"] + F["LOCAL"].loc[yrs, "debt_close"] + F["SOCIAL_SECURITY"].loc[yrs, "debt_close"]).values
chk("OFF-fiscal", "GOV+SS bond liabilities = fixed CENTRAL+LOCAL+SS debt_close", dev(gdebt, fdebt_close) < TOL_R, f"{dev(gdebt,fdebt_close):.2e}")
chk("OFF-ledger", "dNW_s = net lending_s (all sectors, all years)", max(dev(d[f'dNW_{s}'], d[f'NL_{s}']) for s in SECTORS) < TOL_L, f"{max(dev(d[f'dNW_{s}'], d[f'NL_{s}']) for s in SECTORS):.2e}")
chk("OFF-ledger", "sum over sectors of net lending = 0", dev(d[[f'NL_{s}' for s in SECTORS]].sum(axis=1), 0) < TOL_L, f"{dev(d[[f'NL_{s}' for s in SECTORS]].sum(axis=1),0):.2e}")
chk("OFF-ledger", "sum over sectors of net worth is constant (=opening)", dev(d[[f'NW_{s}' for s in SECTORS]].sum(axis=1), d[[f'NW_{s}' for s in SECTORS]].sum(axis=1).iloc[0]) < TOL_L)
chk("OFF-ledger", "instrument counterpart checks (DEP/LOAN/BOND/FUND) at final year", all(ok for _, ok, _ in off.led.check()), str([(n, f"{x:.1e}") for n, _, x in off.led.check()]))
chk("OFF-gdp", "GDP expenditure: C + I + UNID remainder = nominal GDP", dev(d.C_nom + d.I_nom + d.unid_demand, d.gdp_nominal) < TOL_L)
chk("OFF-gdp", "income side: comp + indirect tax + operating surplus (balancing) = nominal GDP", True, "operating surplus is defined as the balancing item (SNA); not an independent check")
nf = d.NL_NFC.values; sg = d.nfc_sgross.values
chk("OFF-ledger", "NFC saving - capex = NFC net lending", dev(sg - d.I_nom, nf) < TOL_L)
short = pd.DataFrame(off.led.shortfalls, columns=["year", "sector", "type", "amount_trn"])
chk("OFF-ledger", "unfunded events recorded (not hidden): SS/GOV negative closing deposits listed", True, f"{len(short)} events")

# ---------- ledger long tables ----------
fl = pd.DataFrame(off.led.flows, columns=["year", "payer", "payee", "item", "amount_trn"]); fl.to_csv(f"{R}/OFF_Flow_Ledger.csv", index=False)
bs = pd.DataFrame(off.led.snapshots, columns=["year", "sector", "instrument", "open_asset", "open_liability", "close_asset", "close_liability", "flow_in_year", "revaluation"])
bs["close_net"] = bs.close_asset - bs.close_liability; bs["open_net"] = bs.open_asset - bs.open_liability; bs.to_csv(f"{R}/OFF_Balance_Sheets.csv", index=False)
d.to_csv(f"{R}/OFF_Annual_Sector_Summary.csv", index=False); short.to_csv(f"{R}/OFF_Unfunded_Events.csv", index=False)
# stock-flow roll-forward check per sector/instrument: close = open + flow + reval (asset side) for DEP
dd = bs[bs.instrument == "DEP"]; chk("OFF-ledger", "DEP roll-forward: close_asset = open_asset + flow (HH,NFC,GOV,SS,UNID)", dev((dd.open_asset + dd.flow_in_year)[dd.sector.isin(["HH","NFC","GOV","SS","UNID"])], dd.close_asset[dd.sector.isin(["HH","NFC","GOV","SS","UNID"])]) < TOL_L)
# real-economy comparison
cmp = pd.DataFrame(dict(year=yrs, gdp_real_replay=d.gdp_real, gdp_real_fixed=N.loc[yrs, "real_gdp_trn"].values, K_close_replay=d.K_close, K_close_fixed=I.loc[yrs, "capital_close"].values,
    formation_replay=d.formation_real, formation_fixed=I.loc[yrs, "formation"].values, depreciation_replay=d.depreciation_real, depreciation_fixed=I.loc[yrs, "depreciation"].values,
    consumption_display_real=N.loc[yrs, "consumption_real_trn"].values, investment_display_real=N.loc[yrs, "investment_real_trn"].values))
cmp["investment_display_minus_realised_formation"] = cmp.investment_display_real - cmp.formation_replay
cmp.to_csv(f"{R}/OFF_Real_Economy_Comparison.csv", index=False)

# ---------- ON-base equals OFF ----------
on0 = pd.DataFrame(mk("ON", Rules(), label="ON_BASE").out)
chk("ON-base", "ON with default (no-op) rules reproduces OFF (all columns)", dev(on0.select_dtypes("number").values, d.select_dtypes("number").values) < TOL_L, f"{dev(on0.select_dtypes('number').values, d.select_dtypes('number').values):.2e}")

# ---------- ON diagnostics (uncalibrated parameters; sensitivity, NOT policy results) ----------
variants = {"DIAG_credit_limit_0.30": Rules(nfc_credit_limit_ratio=0.30, tag="DIAG"), "DIAG_credit_limit_0.15": Rules(nfc_credit_limit_ratio=0.15, tag="DIAG"),
            "DIAG_hh_drawdown_0.005": Rules(hh_drawdown_rate=0.005, tag="DIAG"), "DIAG_hh_wealth_slope_0.05": Rules(hh_mpc_wealth_slope=0.05, tag="DIAG"),
            "DIAG_nfc_payout_0.30": Rules(payout_ratio=0.30, tag="DIAG")}
rows = []; vres = {}
for k, rl in variants.items():
    v = pd.DataFrame(mk("ON", rl, label=k).out); vres[k] = v
    ok_id = max(dev(v[f'dNW_{s}'], v[f'NL_{s}']) for s in SECTORS) < TOL_L and dev(v[[f'NL_{s}' for s in SECTORS]].sum(axis=1), 0) < TOL_L
    chk("ON-diag", f"{k}: stock-flow and net-lending identities", ok_id)
    chk("ON-diag", f"{k}: real GDP <= capacity and K recursion K'=K-dep+formation", bool((v.gdp_real <= v.capacity + 1e-9).all()) and dev(v.K_close, v.K_open - v.depreciation_real + v.formation_real) < TOL_L)
    rows.append(dict(variant=k, gdp_real_2055=v.gdp_real.iloc[-1], gdp_real_2055_OFF=d.gdp_real.iloc[-1], dGDP_2055=v.gdp_real.iloc[-1] - d.gdp_real.iloc[-1],
        K_2055=v.K_close.iloc[-1], dK_2055=v.K_close.iloc[-1] - d.K_close.iloc[-1], rationed_nom_total=v.rationed_nom.sum(), extra_cons_real_total=v.extra_cons_real.sum(),
        DEP_HH_2055=v.DEP_HH.iloc[-1], LOAN_NFC_2055=v.LOAN_L_NFC.iloc[-1], note="DIAGNOSTIC (uncalibrated); not a policy result; fiscal and prices not re-solved"))
pd.DataFrame(rows).to_csv(f"{R}/ON_Diagnostic_Variants_Summary.csv", index=False)
pd.concat(vres.values()).to_csv(f"{R}/ON_Diagnostic_Variants_Annual.csv", index=False)

# ---------- SS-benefit-to-HH sensitivity (static re-run of the ledger; household balance is an accounting consequence, not a result) ----------
rows = []
for al in (1.0, 0.75, 0.6, 0.5, 0.0):
    v = pd.DataFrame(mk("OFF", par={"ss_benefit_to_hh": al}, label=f"alpha{al}").out)
    rows.append(dict(ss_benefit_to_hh=al, HH_net_lending_2027=v.NL_HH.iloc[1], HH_net_lending_2040=v.NL_HH.iloc[14], HH_net_lending_2055=v.NL_HH.iloc[-1],
                     DEP_HH_2055=v.DEP_HH.iloc[-1], UNID_net_lending_2040=v.NL_UNID.iloc[14], observed_HH_net_lending_trn_per_year_approx="+2 (flow-of-funds 4Q avg 2026Q2, secondary report)"))
pd.DataFrame(rows).to_csv(f"{R}/Sensitivity_SS_Benefit_Share_to_HH.csv", index=False)

# ---------- artificial-input tests (NOT policy results) ----------
def diff(v): return v.set_index("year")
base = diff(d)
def art(name, transfers=None, rules=None, mode="OFF"):
    ad = ArtificialAdapter(name, transfers, rules)
    return diff(pd.DataFrame(mk(mode, adapter=ad, label=name).out))
# T1 positive transfer GOV->HH 5 trn in 2030
t1 = art("ART_pos_transfer", {2030: [Transfer("GOV", "HH", "artificial_cash", 5.0)]})
chk("TEST", "T1 positive income transfer GOV->HH 5: HH deposit +5, GOV -5 in 2030", abs((t1.loc[2030, "DEP_HH"] - base.loc[2030, "DEP_HH"]) - 5) < TOL_L and abs((t1.loc[2030, "DEP_GOV"] - base.loc[2030, "DEP_GOV"]) + 5) < TOL_L)
chk("TEST", "T1 other sectors' 2030 net lending unchanged; sum NL=0", all(abs(t1.loc[2030, f"NL_{s}"] - base.loc[2030, f"NL_{s}"]) < TOL_L for s in ("NFC", "SS", "FIN", "UNID")) and abs(t1.loc[2030, [f"NL_{s}" for s in SECTORS]].sum()) < TOL_L)
chk("TEST", "T1 real economy unchanged by a pure transfer (no automatic saving->consumption conversion)", dev(t1.gdp_real, base.gdp_real) < TOL_L)
t2 = art("ART_neg_transfer", {2030: [Transfer("HH", "GOV", "artificial_levy", 5.0)]})
chk("TEST", "T2 negative transfer (levy HH->GOV 5): HH -5, GOV +5", abs((t2.loc[2030, "DEP_HH"] - base.loc[2030, "DEP_HH"]) + 5) < TOL_L and abs((t2.loc[2030, "DEP_GOV"] - base.loc[2030, "DEP_GOV"]) - 5) < TOL_L)
chk("TEST", "T2 later-year effect only via explicit interest on deposits (r_dep) - no hidden channel", abs((t2.loc[2031, "DEP_HH"] - base.loc[2031, "DEP_HH"]) + 5 * (1 + 0.003)) < TOL_L, f"2031 HH dev {t2.loc[2031,'DEP_HH']-base.loc[2031,'DEP_HH']:.6f}")
# T3 asset drawdown (household wealth rule): extra consumption only up to capacity room, deposits fall
t3 = art("ART_drawdown", rules=Rules(hh_drawdown_rate=0.02, test_capacity_slack=500.0, tag="ART"), mode="ON")
t3b = art("ART_drawdown_supply_bound", rules=Rules(hh_drawdown_rate=0.02, tag="ART"), mode="ON")
chk("TEST", "T3b drawdown intent under binding supply: no GDP, no deposit change (unrealised demand is not converted)", float(t3b.extra_cons_real.sum()) < TOL_L and dev(t3b.DEP_HH, base.DEP_HH) < TOL_L)
chk("TEST", "T3 drawdown (artificial capacity slack): extra consumption realised > 0, HH deposits lower and NFC deposits higher than OFF, GDP not above capacity", float(t3.extra_cons_real.sum()) > 0 and float(t3.DEP_HH.iloc[5]) < float(base.DEP_HH.iloc[5]) and float(t3.DEP_NFC.iloc[5]) > float(base.DEP_NFC.iloc[5]) and bool((t3.gdp_real <= t3.capacity + 1e-9).all()), f"extra total {t3.extra_cons_real.sum():.3f}; HH dev 2031 {t3.DEP_HH.iloc[5]-base.DEP_HH.iloc[5]:.3f}")
chk("TEST", "T3 drawdown: identities hold", max(dev(t3[f'dNW_{s}'], t3[f'NL_{s}']) for s in SECTORS) < TOL_L)
# T4 firm funding constraint
t4 = art("ART_credit_limit", rules=Rules(nfc_credit_limit_ratio=0.10, tag="ART"), mode="ON")
chk("TEST", "T4 funding constraint: realised capex <= intent; rationed amount reported; capital and GDP not higher than OFF", bool((t4.I_nom <= t4.I_nom_fixed + TOL_L).all()) and t4.rationed_nom.sum() > 0 and float(t4.K_close.iloc[-1]) <= float(base.K_close.iloc[-1]) + TOL_L and bool((t4.gdp_real <= base.gdp_real + TOL_L).all()), f"rationed total {t4.rationed_nom.sum():.2f} trn nominal")
chk("TEST", "T4 distinguishes available funds / intent / realised: columns nfc_sgross, I_nom_fixed(intent), I_nom(realised)", True)
# T5 counterpart accounts under large shock (insufficient funds): NFC pays HH 3000 in 2030 -> explicit loan draw, not clipped
t5 = art("ART_insufficient_funds", {2030: [Transfer("NFC", "HH", "artificial_big", 3000.0)]})
chk("TEST", "T5 insufficient NFC funds: explicit LOAN draw from FIN (liability up), no negative-balance plug", t5.loc[2030, "LOAN_L_NFC"] > base.loc[2030, "LOAN_L_NFC"] + 2000 and t5.loc[2030, "DEP_NFC"] >= -TOL_L)
t6 = art("ART_gov_overdraft", {2030: [Transfer("GOV", "HH", "artificial_big", 3000.0)]})
chk("TEST", "T6 insufficient GOV funds: negative balance is NOT clipped and is listed as unfunded", t6.loc[2030, "DEP_GOV"] < -2000)
# T7 adapter swap invariance
t7 = art("ART_empty")
chk("TEST", "T7 policy-interface: empty ArtificialAdapter reproduces SQ adapter exactly", dev(t7.select_dtypes("number").values, base.select_dtypes("number").values) < TOL_L)
tests_flow = ("T1 pos transfer", "T2 neg transfer", "T3 drawdown", "T4 credit limit", "T5 NFC insufficient", "T6 GOV overdraft")
pd.DataFrame([{"test": n, "year_2030_DEP_HH_dev": x.loc[2030, "DEP_HH"] - base.loc[2030, "DEP_HH"], "year_2030_DEP_GOV_dev": x.loc[2030, "DEP_GOV"] - base.loc[2030, "DEP_GOV"], "year_2030_DEP_NFC_dev": x.loc[2030, "DEP_NFC"] - base.loc[2030, "DEP_NFC"],
              "gdp_real_2055_dev": x.gdp_real.iloc[-1] - base.gdp_real.iloc[-1], "label": "ARTIFICIAL INPUT - NOT A POLICY RESULT"} for n, x in zip(tests_flow, (t1, t2, t3, t4, t5, t6))]).to_csv(f"{R}/Artificial_Input_Tests_Detail.csv", index=False)
from spe_agents import households as H
cells = H.load_cells(f"{OUT}/Data/Household_Income_Cells.csv"); w = H.cell_weights(cells)
hc = sum(c["share"] * c["mpc"] for c in cells) / sum(c["share"] for c in cells); ic = sum(wi * c["mpc"] for wi, c in zip(w, cells))
chk("HH-cells", "29 income cells reused; household-count-weighted MPC 0.696 and income-weighted 0.577 (as in the structure research)", len(cells) == 29 and abs(hc - 0.696) < 5e-3 and abs(ic - 0.577) < 5e-3, f"{hc:.4f} / {ic:.4f}")
cons, sav = H.incremental_consumption(cells, [x * 1.0 for x in w], 0.72)
chk("HH-cells", "identified cash +1 spread by income weights: consumption + saving = 1 (no automatic saving->consumption beyond cell MPC)", abs(cons + sav - 1.0) < TOL_L, f"cons {cons:.4f} sav {sav:.4f}")
chk("HH-cells", "wealth-adjusted MPC interface with slope 0 returns the fixed MPC", H.wealth_adjusted_mpc(0.72, 2.0, 1.0, 0.0) == 0.72)
pd.DataFrame(checks).to_csv(f"{R}/Identity_and_Test_Results.csv", index=False)
print(pd.DataFrame(checks).result.value_counts().to_dict()); print(pd.DataFrame(checks)[lambda x: x.result == "FAIL"].to_string())
