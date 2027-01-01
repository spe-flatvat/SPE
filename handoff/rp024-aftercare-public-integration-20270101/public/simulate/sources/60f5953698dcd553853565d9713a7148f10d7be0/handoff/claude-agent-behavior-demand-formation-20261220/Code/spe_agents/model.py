"""Annual agent/fund-flow run for one fixed-model series (SQ C-0.5 BACKGROUND).
mode OFF: replay fixed flows through the ledger and re-derive K / capacity / real GDP (must equal fixed values).
mode ON : same, plus agent rules (credit access limit on NFC lagged-funds capex, HH wealth/drawdown consumption increments, payout).
Default ON parameters change nothing (ON == OFF). All rule parameters are DIAGNOSTIC / UNCALIBRATED.
Units: JPY trillion; real = 2026 prices."""
import csv
import pandas as pd
from .ledger import Ledger, SECTORS, INSTR
from .adapters import Rules, Transfer

DELTA = 0.07790225103535901   # B113 delta (Patches.json B113_reallocation) = Investment.csv depreciation/capital_open
ALPHA, LAB_EXP = 0.35, 0.65
Y0, K0 = 580.0, 1646.488988859231
PAR = dict(r_dep=0.003, r_loan=0.012, ss_benefit_to_hh=1.0, other_rev_payer="UNID",
           wage_scale=1.0, cons_scale=1.0, ss_reserve_drawdown=False)  # last three added in the statistical-integration build; defaults reproduce the foundation exactly


def load(src, policy="SQ", cond="C", path="NEGATIVE_M05", risk="BACKGROUND"):
    A = pd.read_csv(f"{src}/Annual.csv"); I = pd.read_csv(f"{src}/Investment.csv")
    sel = lambda d: d[(d.condition == cond) & (d.path == path) & (d.risk_case == risk) & (d.policy == policy)].set_index("year")
    N = pd.read_csv(f"{src}/Native_Annual_{cond}_{path}__{risk}.csv"); N = N[N.policy == policy].set_index("year")
    F = pd.read_csv(f"{src}/Native_Fiscal_{cond}_{path}__{risk}.csv"); F = F[F.policy == policy]
    return sel(A), sel(I), N, {s: F[F.scope == s].set_index("year") for s in F.scope.unique()}


def read_opening(path):
    return list(csv.DictReader(open(path, encoding="utf-8")))


class Run:
    def __init__(self, src, opening_csv, adapter, mode="OFF", rules=None, par=None, label=""):
        self.par = dict(PAR, **(par or {})); self.mode = mode; self.adapter = adapter
        self.rules = rules or Rules(); self.label = label or mode
        self.A, self.I, self.N, self.F = load(src)
        self.led = Ledger()
        for r in read_opening(opening_csv):
            if r["side"] == "A": self.led.A[r["sector"]][r["instrument"]] += float(r["value_trn"])
            else: self.led.L[r["sector"]][r["instrument"]] += float(r["value_trn"])
        self.led.fin_sync()
        # FIN net worth is set to zero at opening by construction (derived, not observed): OTHER asset carries the difference
        fa = sum(self.led.A["FIN"].values()) ; fl = sum(self.led.L["FIN"].values())
        self.led.A["FIN"]["OTHER"] += fl - fa; self.fin_nw_open_derived = fl - fa
        self.K = float(self.I.loc[2026, "capital_open"]); self.out = []; self.prev_sgross = None; self.prev_dep_nfc_free = None
        self.nw_prev = {s: self.nw(s) for s in SECTORS}

    def nw(self, s):
        return sum(self.led.A[s].values()) - sum(self.led.L[s].values())

    def run(self, years=range(2026, 2056)):
        for t in years: self.year(t)
        return self

    def year(self, t):
        L, P, rl = self.led, self.par, self.rules
        a, iv, n = self.A.loc[t], self.I.loc[t], self.N.loc[t]
        cen, loc, ss, gg = (self.F[k].loc[t] for k in ("CENTRAL", "LOCAL", "SOCIAL_SECURITY", "GENERAL_GOVERNMENT"))
        L.begin_year(t)
        extra = self.adapter.extra_transfers(t, None)
        ar = self.adapter.rules(t, None); rl = ar if ar.tag != "BASE" else rl
        defl = float(n["implicit_gdp_deflator"])
        # ---- real side (capacity uses opening K; labour/technology/desired are fixed exogenous inputs in this build) ----
        tech, labi, dis = float(iv["technology"]), float(iv["labor_index"]), float(iv["disruption"])
        cap = Y0 * tech * dis * (self.K / K0) ** ALPHA * labi ** LAB_EXP
        if self.mode == "ON": cap += rl.test_capacity_slack
        # ---- NFC investment intent and funding (lagged funds) ----
        I_fix_real = float(iv["formation"]); I_fix_nom = float(iv["nominal_realized_formation_at_output_price"] or 0.0)
        I_fix_nom = 0.0 if pd.isna(I_fix_nom) else I_fix_nom
        I_nom, I_real, rationed = I_fix_nom, I_fix_real, 0.0
        if self.mode == "ON" and rl.nfc_credit_limit_ratio is not None and self.prev_sgross is not None:
            gdp_prev = float(self.N.loc[t - 1, "nominal_gdp_trn"])
            head = max(0.0, rl.nfc_credit_limit_ratio * gdp_prev - L.L["NFC"]["LOAN"])
            avail = max(0.0, self.prev_sgross) + max(0.0, L.A["NFC"]["DEP"] - rl.nfc_min_cash) + head
            if avail < I_fix_nom:
                rationed = I_fix_nom - avail; I_nom = avail
                I_real = I_fix_real * (I_nom / I_fix_nom)
        dI_real = I_fix_real - I_real
        # ---- household extra consumption (diagnostic hooks) ----
        extra_real = 0.0
        if self.mode == "ON" and (rl.hh_drawdown_rate or rl.hh_mpc_wealth_slope):
            dep0 = max(0.0, L.A["HH"]["DEP"]); inc_nom = float(n["b5_wage_bill"])
            ref = getattr(self, "_ref_ratio", None)
            if ref is None: self._ref_ratio = ref = dep0 / inc_nom
            extra_nom = rl.hh_drawdown_rate * dep0 + rl.hh_mpc_wealth_slope * (dep0 / inc_nom - ref) * inc_nom
            extra_real = max(0.0, extra_nom) / defl
        desired_fix = float(iv["desired"]); gdp_fix_real = min(desired_fix, float(iv["capacity"]))
        room = max(0.0, cap - gdp_fix_real) if self.mode == "ON" else 0.0
        extra_real_done = min(extra_real, room) if extra_real > 0 else 0.0
        desired_on = desired_fix - dI_real + extra_real_done
        gdp_real = min(desired_on, cap) if self.mode == "ON" else min(desired_fix, cap)
        gdp_nom = float(n["nominal_gdp_trn"]) * gdp_real / float(n["real_gdp_trn"])
        # ---- nominal flows ----
        wage = float(n["b5_wage_bill"]) * P["wage_scale"]; emp = float(n["b5_employer_contribution"]); hhc = float(n["b5_household_contribution"])
        itx, vat, ctx, otx = (float(n[k]) for k in ("income_tax", "consumption_tax", "corporate_tax", "other_tax"))
        cons_real = float(n["consumption_real_trn"]); C_nom = cons_real * defl * P["cons_scale"] + extra_real_done * defl
        # interest (diagnostic rates; FIN is the counterparty)
        rd, rln = P["r_dep"], P["r_loan"]
        L.pay("FIN", "HH", "deposit_interest", rd * L.A["HH"]["DEP"]); L.pay("HH", "FIN", "loan_interest", rln * L.L["HH"]["LOAN"])
        L.pay("NFC", "FIN", "loan_interest", rln * L.L["NFC"]["LOAN"]); L.pay("FIN", "NFC", "deposit_interest", rd * max(0.0, L.A["NFC"]["DEP"]))
        int_nfc = rln * L.L["NFC"]["LOAN"] - rd * max(0.0, L.A["NFC"]["DEP"])
        gov_int_paid = float(cen["interest_paid"] + loc["interest_paid"]); L.pay("GOV", "FIN", "gg_interest_paid", gov_int_paid)
        L.pay("SS", "FIN", "gg_interest_paid", float(ss["interest_paid"]))
        L.pay("FIN", "GOV", "gg_interest_received", float(cen["interest_received"] + loc["interest_received"]))
        L.pay("FIN", "SS", "gg_interest_received", float(ss["interest_received"]))
        # production, income and tax
        L.pay("NFC", "HH", "wage", wage); L.pay("NFC", "SS", "employer_contribution", emp); L.pay("HH", "SS", "household_contribution", hhc)
        L.pay("HH", "GOV", "income_tax", itx); L.pay("NFC", "GOV", "corporate_tax", ctx); L.pay("NFC", "GOV", "other_tax", otx)
        L.pay("HH", "NFC", "consumption_incl_vat", C_nom); L.pay("NFC", "GOV", "consumption_tax", vat)
        prof_after = gdp_nom - wage - emp - vat - otx - ctx - int_nfc
        pay_out = max(0.0, rl.payout_ratio * prof_after) if self.mode == "ON" else 0.0
        if pay_out: L.pay("NFC", "HH", "dividends", pay_out)
        # general government internal structure (derived from the fixed scopes; see Data/Parameters.csv)
        contrib = float(n["social_contributions"]); imp_c = contrib - emp - hhc
        L.pay("UNID", "SS", "contribution_unclassified_payer(imputed)", imp_c); t_ss = float(ss["primary_revenue"]) - contrib
        other_rev = float(gg["primary_revenue"]) - float(gg["tax"]) - contrib
        gov_exp_ext = float(gg["primary_expenditure"]) - float(ss["primary_expenditure"])
        L.pay("GOV", "SS", "gov_to_ss_transfer", t_ss); L.pay("UNID", "GOV", "other_revenue_unclassified_payer", other_rev)
        L.pay("GOV", "UNID", "gov_expenditure_unclassified_payee", gov_exp_ext)
        ben = float(ss["primary_expenditure"]); al = P["ss_benefit_to_hh"]
        L.pay("SS", "HH", "ss_benefits_to_hh", al * ben); L.pay("SS", "UNID", "ss_benefits_other_payee", (1 - al) * ben)
        for tr in extra: L.pay(tr.payer, tr.payee, "ART:" + tr.item, tr.amount)
        # GDP expenditure side: unidentified remainder shown explicitly (government purchases, net exports, inventories)
        unid_demand = gdp_nom - C_nom - I_nom
        L.pay("UNID", "NFC", "demand_remainder_unidentified", unid_demand)
        # financing: central bond issuance (fixed) bought by FIN
        iss = float(cen["net_issuance"]); 
        if iss: L.issue_bond("GOV", "FIN", iss)
        if P["ss_reserve_drawdown"]:   # diagnostic: SS draws its own OTHER assets (book value) into deposits before any shortfall is recorded
            x = min(max(0.0, -L.A["SS"]["DEP"]), L.A["SS"]["OTHER"])
            if x > 0:
                L.A["SS"]["OTHER"] -= x; L._flow[("SS", "OTHER")] -= x; L.A["SS"]["DEP"] += x; L._flow[("SS", "DEP")] += x
                L.A["FIN"]["OTHER"] += x   # the asset is sold to FIN against a deposit (explicit counterparty)
                L.sector_acct[(t, "SS")]["fin:reserve_drawdown"] += x
        L.settle_year(borrow_sectors=("NFC", "HH"))
        L.end_year()
        # ---- real stock update ----
        dep_real = DELTA * self.K if t > 2026 else 0.0
        K_close = self.K - dep_real + I_real
        nl = {s: sum(v for k, v in L.sector_acct[(t, s)].items() if k.startswith("receipt:")) - sum(v for k, v in L.sector_acct[(t, s)].items() if k.startswith("outlay:")) for s in SECTORS}
        nw = {s: self.nw(s) for s in SECTORS}
        sgross = nl["NFC"] + I_nom
        row = dict(year=t, mode=self.label, K_open=self.K, K_close=K_close, formation_real=I_real, formation_fixed=I_fix_real, depreciation_real=dep_real,
                   capacity=cap, desired_on=desired_on, desired_fixed=desired_fix, gdp_real=gdp_real, gdp_real_fixed=float(n["real_gdp_trn"]),
                   gdp_nominal=gdp_nom, gdp_nominal_fixed=float(n["nominal_gdp_trn"]), C_nom=C_nom, I_nom=I_nom, I_nom_fixed=I_fix_nom, unid_demand=unid_demand,
                   gov_exp_unid=gov_exp_ext, rationed_nom=rationed, extra_cons_real=extra_real_done, nfc_sgross=sgross, nfc_net_lending=nl["NFC"], nfc_payout=pay_out)
        for s in SECTORS:
            row[f"NL_{s}"] = nl[s]; row[f"dNW_{s}"] = nw[s] - self.nw_prev[s]; row[f"NW_{s}"] = nw[s]
        for s in ("HH", "NFC", "GOV", "SS", "FIN", "UNID"):
            row[f"DEP_{s}"] = L.A[s]["DEP"]; row[f"LOAN_L_{s}"] = L.L[s]["LOAN"]
        row["BOND_GOV"] = L.L["GOV"]["BOND"]; row["BOND_FIN"] = L.A["FIN"]["BOND"]
        row["gg_pb_fixed"] = float(a["gg_pb"]); row["gov_ss_pb_ledger"] = (nl["GOV"] + nl["SS"]) + gov_int_paid + float(ss["interest_paid"]) - float(cen["interest_received"] + loc["interest_received"]) - float(ss["interest_received"])
        self.out.append(row); self.nw_prev = nw; self.K = K_close; self.prev_sgross = sgross
