"""Agent-behaviour demand formation on top of the income-formation/redistribution engine (IncRun).
Switches (par): hh_beh, firm_beh, gov_id. All off == IncRun FULL exactly (regression 1e-9).  Fixed B12-12 real path (capacity, deflator, fiscal, delivery_ratio, depreciation) is an INPUT;
derived capital candidate K_cand is tracked in separate columns and does NOT feed GDP (no native GDP recomputation).  Behaviour coefficients: see Data/Behavior_Parameters.csv (status per row).
Decision phases per year: (0) opening state (1) current-year income (2) desired demand (3) funding limits -> approved/financed (4) supply realisation (delivery ratio, fixed-GDP ceiling) (5) settlement in ledger (6) carry-forward."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
from run_income import IncRun
from spe_agents.ledger import SECTORS
import income_model as M

BP0 = dict(  # name: (value, status)  -- status: OBS_INIT = initial/ratio from observed FY2024 original; UNCAL = uncalibrated diagnostic coefficient
 rho_y=(0.5, "UNCAL"), kappa_c=(0.7, "UNCAL"), mpc_trans=(0.3, "UNCAL"), c_wealth=(0.04, "UNCAL"), floor_h=(0.35, "UNCAL"), dd_h=(0.5, "UNCAL"), amort_h=(0.04, "UNCAL"), credit_h_mult=(1.0, "UNCAL"),
 phi_e=(0.1, "UNCAL"), u_star=(0.95, "UNCAL"), floor_n=(0.3, "UNCAL"), dd_n=(0.5, "UNCAL"), credit_n_mult=(1.0, "UNCAL"), profit_cap=(1.5, "UNCAL"), g_ema=(0.5, "UNCAL"),
 income_shock=(0.0, "TEST_ONLY"), credit_squeeze=(1.0, "TEST_ONLY"), liquidity_shock=(0.0, "TEST_ONLY"))

class BehRun(IncRun):
    def __init__(self, src, opening_csv, P, par=None, adapter=None, label="BEH", bp=None):
        par = dict(dict(hh_beh=False, firm_beh=False, gov_id=False), **(par or {}))
        super().__init__(src, opening_csv, P, par, adapter, label)
        self.bp = {k: v[0] for k, v in BP0.items()}; self.bp.update(bp or {})
        self.dec = []; self.st = {}; self.Kc = float(self.I.loc[2026, "capital_open"]); self.Kc_rows = []
        # observed-ratio initial conditions (OBS_INIT)
        self.w_star = P["HH_dep_obs"] / P["HH_disp"] if "HH_dep_obs" in P else 1125.7015 / P["HH_disp"]
        self.apc0 = P["HH_cons"] / (P["HH_disp"] + P["HH_pens_adj"]); self.lev_h = 414.3465 / P["HH_disp"]
        self.hous_ratio = P["HH_GFCF"] / P["HH_disp"]; self.npish_c_ratio = P["NPISH_cons"] / P["HH_cons"]
        self.zeta = 592.1435 / (P["NFC_os_net"] + P["NFC_CFC"]); self.x_ratio = P["gdp_X"] / P["gdp_gdp"]
        self.m_ratio = P["gdp_M"] / (P["gdp_Cpriv"] - P["NPISH_CFC"] + P["gdp_G"] - P["GG_CFC"] + P["gdp_GFCF"] + P["gdp_X"])      # import content of cash final spending incl. exports (CFC is own-production, no imports); self.gg_gfcf_ratio = P["GG_GFCF"] / P["gdp_gdp"]; self.npish_i_ratio = P["NPISH_GFCF"] / P["gdp_gdp"]
        self.gg_gfcf_ratio = P["GG_GFCF"] / P["gdp_gdp"]; self.npish_i_ratio = P["NPISH_GFCF"] / P["gdp_gdp"]
        self.vK = float(self.I.loc[2026, "capital_open"]) / 580.0
        self.sh_bus = P["NFC_GFCF"] / (P["NFC_GFCF"] + P["FIN_GFCF"])
    def trial(self, t):
        import copy
        snap = (copy.deepcopy(self.led), len(self.rows), dict(self.nw_prev), dict(self.st), self.Kc); n0 = len(self.rows)
        self.year(t); res = dict(self.rows[-1]); self.led, _, self.nw_prev, self.st, self.Kc = snap; del self.rows[n0:]
        return res
    # ------------------------------------------------------------------
    def year(self, t):
        if not (self.par["hh_beh"] or self.par["firm_beh"] or self.par["gov_id"] or self.par.get("force_new_path")): return super().year(t)
        if t == 2026 and (self.par["hh_beh"] or self.par["firm_beh"] or self.par["gov_id"]):     # anchor year: fixed path, no behaviour (formation 0); behaviour state initialised from it
            super().year(t); r0 = self.rows[-1]; self.st.update(Yp=r0["HH_disposable"], C=r0["HH_consumption"], Yr=580.0, g=0.0, gap=0.0); r0["HH_housing_inv"] = r0.get("HH_capex", 0.0); r0["K_cand"] = self.Kc; r0["K_fixed_close"] = float(self.I.loc[2026, "capital_close"]); r0["defl"] = float(self.N.loc[2026, "implicit_gdp_deflator"]); return
        L, P, par, bp = self.led, self.P, self.par, dict(self.bp); a, iv, n = self.A.loc[t], self.I.loc[t], self.N.loc[t]
        if self.adapter and hasattr(self.adapter, "behavior_overrides"): bp.update(self.adapter.behavior_overrides(t, None))
        cen, loc, ss, gg = (self.F[k].loc[t] for k in ("CENTRAL", "LOCAL", "SOCIAL_SECURITY", "GENERAL_GOVERNMENT"))
        L.begin_year(t); gdp = float(n["nominal_gdp_trn"]); defl = float(n["implicit_gdp_deflator"]); k = gdp / self.gdpO
        Pt = float(n["b5_wage_bill"]); I_nom = float(iv["nominal_realized_formation_at_output_price"]); I_nom = 0.0 if pd.isna(I_nom) else I_nom
        C_old = float(n["consumption_real_trn"]) * defl
        emp, hhc = float(n["b5_employer_contribution"]), float(n["b5_household_contribution"]); contrib = float(n["social_contributions"]); imp = contrib - emp - hhc
        itx, vat, ctx, otx = (float(n[x]) for x in ("income_tax", "consumption_tax", "corporate_tax", "other_tax"))
        # ---------- (1) income formation (identical to IncRun FULL) ----------
        comp = Pt * P["HH_comp"] / P["HH_prim_net"]; os_hh = Pt * P["HH_os_net"] / P["HH_prim_net"]; ph_rec, ph_pay = Pt * P["HH_prop_rec"] / P["HH_prim_net"], Pt * P["HH_prop_pay"] / P["HH_prim_net"]
        wages = comp - emp; dep_nom = float(iv["depreciation"]) * defl; subs = P["gdp_subs"] / self.gdpO * gdp; tprod = vat + otx
        os_tot = gdp - comp - (tprod - subs) - dep_nom; fin_sh = P["FIN_os_net"] / (P["FIN_os_net"] + P["NFC_os_net"]); os_fin = max(0.0, (os_tot - os_hh) * fin_sh); os_nfc = os_tot - os_hh - os_fin
        cs = {x: P[x + "_CFC"] / P["gdp_cfc"] for x in ("HH", "NFC", "FIN", "GG", "NPISH")}; cfc = {x: dep_nom * v for x, v in cs.items()}; noncash_g = cfc["GG"] + cfc["NPISH"]
        inc = par["interest_incremental"]
        di = par["r_dep"] * (L.A["HH"]["DEP"] - self.open_dep["HH"]) if inc else 0.0; dl = par["r_loan"] * (L.L["NFC"]["LOAN"] - self.open_loan["NFC"]) if inc else 0.0
        dn = par["r_dep"] * (L.A["NFC"]["DEP"] - self.open_dep["NFC"]) if inc else 0.0; dlh = par["r_loan"] * (L.L["HH"]["LOAN"] - self.open_loan["HH"]) if (inc and par["hh_beh"]) else 0.0
        pr = lambda key: P[key] * k
        ctx_n = ctx * P["NFC_tax"] / (P["NFC_tax"] + P["FIN_tax"])
        ben = float(ss["primary_expenditure"]); b_cash = ben * self.cash_share; b_mk = ben * (1 - self.cash_share) * self.mk_share; b_nm = ben * (1 - self.cash_share) - b_mk
        oth = {"HH": (P["HH_oth_rec"] * k, P["HH_oth_pay"] * k), "NFC": (P["NFC_oth_rec"] * k, P["NFC_oth_pay"] * k), "FIN": (P["FIN_oth_rec"] * k, P["FIN_oth_pay"] * k), "NPISH": (P["NPISH_oth_rec"] * k, 0.0)}
        hh_disp = wages + emp + os_hh + (ph_rec + di - ph_pay - dlh) - itx - (hhc + emp) + (oth["HH"][0] - oth["HH"][1]) + b_cash       # SNA net disposable (cfc_HH excluded)
        # HH interest paid on loans: IncRun books HH loan interest only through NFC-side incremental; here HH pays incremental interest on its own loans (dlh) via CLR below
        tr_hh = tr_nfc = 0.0
        if self.adapter:
            for tr in self.adapter.extra_transfers(t, None):
                if tr.payee == "HH": tr_hh += tr.amount
                if tr.payer == "HH": tr_hh -= tr.amount
                if tr.payee == "NFC": tr_nfc += tr.amount
                if tr.payer == "NFC": tr_nfc -= tr.amount
        if par["hh_beh"]: hh_disp += tr_hh          # adapter transactions are known policy inputs: treated as (transitory) current-year disposable income
        gov_ext = float(gg["primary_expenditure"]) - ben
        # ---------- (2) desired demand ----------
        d = dict(year=t)
        sh_old = {s: P[s + "_GFCF"] / P["gdp_GFCF"] for s in ("HH", "NFC", "FIN", "GG", "NPISH")}
        # household
        st = self.st; Yd = hh_disp * (1 + bp["income_shock"]) if par["hh_beh"] else hh_disp
        Yp = Yd if "Yp" not in st else bp["rho_y"] * st["Yp"] + (1 - bp["rho_y"]) * Yd; Yp_prev = st.get("Yp", Yp)
        dep_h, loan_h = L.A["HH"]["DEP"], L.L["HH"]["LOAN"]
        if par["hh_beh"]:
            C_prev = st.get("C", self.apc0 * Yp_prev)
            Cstar = self.apc0 * Yp + bp["mpc_trans"] * (Yd - Yp) + bp["c_wealth"] * (dep_h - self.w_star * Yp)
            hh_c_des = bp["kappa_c"] * Cstar + (1 - bp["kappa_c"]) * C_prev * (Yp / Yp_prev)
            hh_c_des = max(0.0, hh_c_des); i_hh_des = self.hous_ratio * Yp
            repay = bp["amort_h"] * loan_h; floor_h = bp["floor_h"] * self.w_star * Yp
            lim_h = self.lev_h * bp["credit_h_mult"] * bp["credit_squeeze"] * Yp; room_h = max(0.0, lim_h - (loan_h - repay))
            cash_in = hh_disp + cfc["HH"] - repay + bp["liquidity_shock"] * Yp
            avail_h = cash_in + bp["dd_h"] * max(0.0, dep_h - floor_h); fund_h = avail_h + room_h
            hh_c_ok = min(hh_c_des, fund_h); i_hh_ok = min(i_hh_des, max(0.0, fund_h - hh_c_ok))
            hh_borrow = max(0.0, hh_c_ok + i_hh_ok - avail_h)
            d.update(HH_Yd=Yd, HH_Yp=Yp, HH_Cstar=Cstar, HH_C_desired=hh_c_des, HH_I_desired=i_hh_des, HH_fund=fund_h, HH_room=room_h, HH_floor=floor_h, HH_C_financed=hh_c_ok, HH_I_financed=i_hh_ok, HH_repay=repay, HH_borrow_plan=hh_borrow)
        else:
            hh_c_des = hh_c_ok = C_old * P["HH_cons"] / P["gdp_Cpriv"]; i_hh_des = i_hh_ok = I_nom * sh_old["HH"]; repay = 0.0; hh_borrow = 0.0
        npish_c = hh_c_ok * self.npish_c_ratio if par["gov_id"] else C_old - C_old * P["HH_cons"] / P["gdp_Cpriv"]
        if par["hh_beh"] and not par["gov_id"]: npish_c = hh_c_ok * self.npish_c_ratio
        # firms
        defl_cap = float(iv["capacity"]); dep_real = float(iv["depreciation"]); dr = float(iv["delivery_ratio"]) if not pd.isna(iv["delivery_ratio"]) else 1.0
        if par["firm_beh"]:
            Yr_prev = st.get("Yr", 580.0); g_prev = st.get("g", float(n["real_gdp_trn"]) / 580.0 - 1)
            g_e = bp["g_ema"] * st.get("g", 0.0) + (1 - bp["g_ema"]) * g_prev; Yexp = Yr_prev * (1 + g_e)
            r_e = (os_nfc + os_fin) / (float(iv["capital_open"]) * defl); r_ref = st.setdefault("r_ref", r_e); psi = float(np.clip(r_e / r_ref, 0.0, bp["profit_cap"]))
            repl_w = dep_real * (cs["NFC"] + cs["FIN"]); exp_w = bp["phi_e"] * self.vK * max(0.0, Yexp - bp["u_star"] * defl_cap) * psi
            W_repl, W_exp = repl_w * defl, exp_w * defl
            lag_gap = st.get("gap", 0.0)
            IF = tr_nfc + os_nfc + cfc["NFC"] + (pr("NFC_prop_rec") - pr("NFC_prop_pay") + dn - dl) - ctx_n + (oth["NFC"][0] - oth["NFC"][1]) + subs - lag_gap
            dep_n, loan_n = L.A["NFC"]["DEP"], L.L["NFC"]["LOAN"]; floor_n = bp["floor_n"] * (P["NFC_dep_obs"] if "NFC_dep_obs" in P else 367.9669) / 600.0 * gdp
            lim_n = self.zeta * bp["credit_n_mult"] * bp["credit_squeeze"] * (os_nfc + cfc["NFC"]); room_n = max(0.0, lim_n - loan_n)
            avail_n = max(0.0, IF) + bp["dd_n"] * max(0.0, dep_n - floor_n); fund_n = avail_n + room_n
            fin_repl = min(W_repl * self.sh_bus, fund_n); fin_exp = min(W_exp * self.sh_bus, fund_n - fin_repl)
            firm_fin = (fin_repl + fin_exp) / self.sh_bus      # business total financed orders (NFC part funded; FIN part follows observed split, unconstrained)
            firm_fin = fin_repl / self.sh_bus + fin_exp / self.sh_bus
            firm_ok = firm_fin * dr; firm_borrow = max(0.0, (fin_repl + fin_exp) * dr - avail_n)
            d.update(F_repl_wanted=W_repl, F_exp_wanted=W_exp, F_Yexp_real=Yexp, F_re_ratio=psi, F_IF=IF, F_fund=fund_n, F_room=room_n, F_floor=floor_n, F_fin_repl=fin_repl / self.sh_bus, F_fin_exp=fin_exp / self.sh_bus, F_delivery_ratio=dr, F_delivered=firm_ok, F_borrow_plan=firm_borrow,
                     F_unfunded=(W_repl + W_exp) - firm_fin, F_undelivered=firm_fin - firm_ok)
        else:
            firm_ok = I_nom * (sh_old["NFC"] + sh_old["FIN"]); firm_borrow = 0.0
        # government / foreign identification
        if par["gov_id"]:
            i_gg = self.gg_gfcf_ratio * gdp; rest = gov_ext - i_gg - subs; i_np = self.npish_i_ratio * gdp
            G_np = max(0.0, (P["gdp_G"] - P["GG_CFC"] - P["HH_inkind_mk"]) / self.gdpO * gdp)       # observed GG non-market operating purchases (G minus CFC minus market in-kind), ratio to GDP
            G_np = min(G_np, rest + b_nm); ss_part = min(b_nm, G_np); gov_part = G_np - ss_part; gov_unid = rest - gov_part; ss_unid = b_nm - ss_part
            G_cash = G_np + b_mk; X = self.x_ratio * gdp
            Dpriv = hh_c_ok + i_hh_ok + firm_ok                                # rationable private demand
            ext = G_cash + i_gg + i_np + X + (npish_c - cfc["NPISH"])           # cash spending not rationed (external path / fixed fiscal / NPISH ratio); non-cash CFC excluded
            m = self.m_ratio; Ytot_dem = (1 - m) * (Dpriv + ext) + noncash_g    # domestic production demand: cash spending net of import content + own-production CFC
            s = 1.0
            if Ytot_dem > gdp:
                s = max(0.0, ((gdp - noncash_g) / (1 - m) - ext) / Dpriv) if Dpriv > 0 else 1.0
            hh_c_r, i_hh_r, firm_r = hh_c_ok * s, i_hh_ok * s, firm_ok * s
            M_imp = m * (hh_c_r + i_hh_r + firm_r + ext)
            d.update(RAT_scale=s, RAT_unrealised_C_hh=hh_c_ok - hh_c_r, RAT_unrealised_I_hh=i_hh_ok - i_hh_r, RAT_unrealised_I_firm=firm_ok - firm_r, G_cash=G_cash, G_rest=rest, G_np=G_np, G_unid_outlay=gov_unid + ss_unid, G_total_expenditure=G_cash + noncash_g * (cfc["GG"] / noncash_g if noncash_g else 0), X=X, M=M_imp, I_gg=i_gg, I_npish=i_np)
        else:
            i_gg = I_nom * sh_old["GG"]; i_np = I_nom * sh_old["NPISH"]; rest = gov_ext - i_gg - subs; s = 1.0
            hh_c_r, i_hh_r, firm_r = hh_c_ok, i_hh_ok, firm_ok; m = 0.0; X = 0.0; M_imp = 0.0; G_cash = 0.0
        # ---------- (3)-(5) settlement ----------
        pay = L.pay; frac_dom = 1 - m
        if hh_borrow > 0: L.draw_loan("HH", hh_borrow * 1.0)
        if par["firm_beh"] and firm_borrow > 0: L.draw_loan("NFC", firm_borrow)
        if repay > 0: L.repay_loan("HH", repay)
        def buy(payer, item, amt):
            if par["gov_id"]: pay(payer, "NFC", item, amt * frac_dom); pay(payer, "ROW", item + "_import_content", amt * m)
            else: pay(payer, "NFC", item, amt)
        buy("HH", "consumption_incl_vat", hh_c_r); buy("NPISH", "consumption", npish_c - (cfc["NPISH"] if par["gov_id"] else 0.0))
        buy("HH", "capex_purchase", i_hh_r)
        biz_nfc = firm_r * self.sh_bus if par["firm_beh"] or True else 0; biz_fin = firm_r - biz_nfc
        if par["firm_beh"] or par["gov_id"]:
            buy("NFC", "capex_purchase", biz_nfc); buy("FIN", "capex_purchase", biz_fin)
        else:
            cap = {s_: I_nom * v for s_, v in sh_old.items()}; buy("FIN", "capex_purchase", cap["FIN"]); buy("NFC", "capex_purchase", cap["NFC"])
        buy("GOV", "capex_purchase", i_gg); buy("NPISH", "capex_purchase", i_np)
        if par["gov_id"]:
            buy("GOV", "gov_goods_services_and_staff_via_producer_aggregate", gov_part); pay("SS", "NFC", "ss_inkind_market_purchases", b_mk * frac_dom); pay("SS", "ROW", "ss_inkind_market_purchases_import_content", b_mk * m)
            buy("SS", "ss_inkind_nonmarket_provision_via_producer_aggregate", ss_part)
            pay("GOV", "UNID", "gov_other_outlay_not_purchase_unidentified_payee", gov_unid); pay("SS", "UNID", "ss_nonmarket_outlay_exceeding_identified_G_unidentified", ss_unid)
            pay("ROW", "NFC", "exports", X); pay("NFC", "ROW", "import_content_of_exports", X * m)
            unid_dem = 0.0
        else:
            pay("SS", "NFC", "ss_inkind_market_purchases", b_mk); pay("SS", "UNID", "ss_inkind_nonmarket_provision_unclassified", b_nm); pay("GOV", "UNID", "gov_expenditure_unclassified_payee", rest)
            tot_dem = hh_c_r + npish_c + i_hh_r + firm_r + i_gg + i_np
            if not par["hh_beh"] and not par["firm_beh"]: pass
            unid_dem = gdp - (hh_c_r + npish_c) - (i_hh_r + firm_r + i_gg + i_np) - noncash_g
            pay("UNID", "NFC", "demand_remainder_unidentified", unid_dem)
        pay("NFC", "HH", "wage", wages); pay("NFC", "SS", "employer_contribution", emp); pay("NFC", "HH", "gross_os_hh_mixed_and_imputed_rent", os_hh + cfc["HH"]); pay("NFC", "FIN", "gross_os_fin", os_fin + cfc["FIN"])
        pay("NFC", "GOV", "consumption_tax", vat); pay("NFC", "GOV", "other_production_tax", otx); pay("GOV", "NFC", "production_subsidies", subs)
        pay("HH", "GOV", "income_tax", itx); pay("HH", "SS", "household_contribution", hhc); pay("UNID", "SS", "imputed_contribution_unclassified_payer", imp)
        pay("NFC", "GOV", "corporate_tax", ctx_n); pay("FIN", "GOV", "corporate_tax", ctx - ctx_n)
        pay("SS", "HH", "ss_cash_benefits", b_cash)
        t_ss = float(ss["primary_revenue"]) - contrib; pay("GOV", "SS", "gov_to_ss_transfer", t_ss)
        other_rev = float(gg["primary_revenue"]) - float(gg["tax"]) - contrib; pay("UNID", "GOV", "other_revenue_unclassified_payer", other_rev)
        pay("GOV", "FIN", "gg_interest_paid", float(cen["interest_paid"] + loc["interest_paid"])); pay("SS", "FIN", "gg_interest_paid", float(ss["interest_paid"]))
        pay("FIN", "GOV", "gg_interest_received", float(cen["interest_received"] + loc["interest_received"])); pay("FIN", "SS", "gg_interest_received", float(ss["interest_received"]))
        if par.get("legacy_midyear_interest"):   # regression only: IncRun computed incremental interest on balances AFTER the year's demand/factor payments (order-dependent); new path uses opening balances
            di = par["r_dep"] * (L.A["HH"]["DEP"] - self.open_dep["HH"]); dl = par["r_loan"] * (L.L["NFC"]["LOAN"] - self.open_loan["NFC"]); dn = par["r_dep"] * (L.A["NFC"]["DEP"] - self.open_dep["NFC"])
            hh_disp = wages + emp + os_hh + (ph_rec + di - ph_pay) - itx - (hhc + emp) + (oth["HH"][0] - oth["HH"][1]) + b_cash; hh_prim = wages + emp + os_hh + (ph_rec + di - ph_pay)
        prop = {"HH": (ph_rec + di, ph_pay + dlh), "NFC": (pr("NFC_prop_rec") + dn, pr("NFC_prop_pay") + dl), "FIN": (pr("FIN_prop_rec") + dl + dlh, pr("FIN_prop_pay") + di + dn), "NPISH": (pr("NPISH_prop_rec"), pr("NPISH_prop_pay"))}
        for s_, (r_, p_) in prop.items(): pay("CLR", s_, "property_income_received", r_); pay(s_, "CLR", "property_income_paid", p_)
        pay("ROW", "CLR", "property_income_from_abroad", pr("ROW_prop_pay")); pay("CLR", "ROW", "property_income_to_abroad", pr("ROW_prop_rec"))
        for s_, (r_, p_) in oth.items(): pay("CLR", s_, "other_current_transfers_received", r_); pay(s_, "CLR", "other_current_transfers_paid", p_)
        pay("ROW", "CLR", "other_current_transfers_from_abroad", P["ROW_oth_pay"] * k); pay("CLR", "ROW", "other_current_transfers_to_abroad", P["ROW_oth_rec"] * k)
        if self.adapter:
            for tr in self.adapter.extra_transfers(t, None): pay(tr.payer, tr.payee, "ART:" + tr.item, tr.amount)
        iss = float(cen["net_issuance"])
        if iss: L.issue_bond("GOV", "FIN", iss)
        if par["ss_reserve_drawdown"]:
            x = min(max(0.0, -L.A["SS"]["DEP"]), L.A["SS"]["OTHER"])
            if x > 0:
                L.A["SS"]["OTHER"] -= x; L._flow[("SS", "OTHER")] -= x; L.A["SS"]["DEP"] += x; L._flow[("SS", "DEP")] += x; L.A["FIN"]["OTHER"] += x; L.sector_acct[(t, "SS")]["fin:reserve_drawdown"] += x
        lim = {}
        if par["hh_beh"]: lim["HH"] = lim_h
        if par["firm_beh"]: lim["NFC"] = lim_n
        L.settle_year(borrow_sectors=("NFC", "HH", "NPISH"), loan_limit=lim or None)
        L.end_year()
        # ---------- (6) carry-forward ----------
        Y_d_nom = hh_c_r + npish_c + i_hh_r + firm_r + i_gg + i_np + (G_cash + noncash_g * 0 + cfc["GG"] if par["gov_id"] else 0.0) + X - M_imp if par["gov_id"] else np.nan
        gdp_exp = (hh_c_r + npish_c + i_hh_r + firm_r + i_gg + i_np + G_cash + cfc["GG"] + X - M_imp) if par["gov_id"] else np.nan
        # note: npish_c already includes NPISH CFC (non-cash) in gov_id mode; G includes CFC_GG
        if par["hh_beh"]: st["C"] = hh_c_r
        st["Yp"] = Yp
        if par["firm_beh"]:
            Yr_now = (gdp_exp / defl) if par["gov_id"] else float(n["real_gdp_trn"]); st["g"] = Yr_now / st.get("Yr", 580.0) - 1; st["Yr"] = Yr_now
        st["gap"] = (gdp - gdp_exp) if par["gov_id"] else 0.0
        if par["firm_beh"]:
            dv_real = (firm_r + i_hh_r + i_gg + i_np) / defl; self.Kc = self.Kc * (1 - float(iv["depreciation"]) / float(iv["capital_open"])) + dv_real if t > 2026 else self.Kc
        pf = 1.0; hh_prim = wages + emp + os_hh + (ph_rec + di - ph_pay - dlh)
        row = dict(year=t, mode=self.label, gdp_nominal=gdp, comp_total=comp, os_hh=os_hh, os_nfc=os_nfc, os_fin=os_fin, os_total=os_tot, cfc_model_nominal=dep_nom, defl=defl, ss_cash=b_cash, ss_inkind_market=b_mk, ss_inkind_nonmarket=b_nm,
                   HH_disposable=hh_disp, HH_consumption=hh_c_r, HH_housing_inv=i_hh_r, HH_saving=hh_disp - hh_c_r, C_hh_old_fixed=C_old * P["HH_cons"] / P["gdp_Cpriv"], C_npish=npish_c, I_firm=firm_r, I_gg=i_gg, I_npish=i_np, I_old_fixed=I_nom,
                   X=X, M=M_imp, G_cash=G_cash, G_noncash_cfc=cfc["GG"], gdp_expenditure_side=gdp_exp, demand_gap_vs_fixed_gdp=(gdp - gdp_exp) if par["gov_id"] else np.nan, unid_demand=unid_dem, gov_rest=rest, K_cand=self.Kc, K_fixed_close=float(iv["capital_close"]),
                   NFC_CFC_cash=cfc["NFC"], HH_cfc=cfc["HH"], import_leak_share=m)
        row.update({k_: v for k_, v in d.items() if k_ != "year"})
        nl = {s_: sum(v for kk, v in L.sector_acct[(t, s_)].items() if kk.startswith("receipt:")) - sum(v for kk, v in L.sector_acct[(t, s_)].items() if kk.startswith("outlay:")) for s_ in SECTORS}
        nw = {s_: self._nw(s_) for s_ in SECTORS}
        for s_ in SECTORS: row[f"NL_{s_}"] = nl[s_]; row[f"dNW_{s_}"] = nw[s_] - self.nw_prev[s_]; row[f"NW_{s_}"] = nw[s_]; row[f"DEP_{s_}"] = L.A[s_]["DEP"]
        row["LOAN_L_NFC"] = L.L["NFC"]["LOAN"]; row["LOAN_L_HH"] = L.L["HH"]["LOAN"]; row["NFC_capex"] = biz_nfc; row["HH_capex"] = i_hh_r
        self.rows.append(row); self.nw_prev = nw
