"""Research only (2026-12-31 structural study).  Applies to <stage>/AgentYear.py.  Every switch is unset by default and unset leaves
every number unchanged.  No switch reads the policy name.

SPE_STRUCT_CFC=REPLACEMENT_COST
    Consumption of fixed capital is valued at the capital-goods price that already values investment orders and capital
    formation (engine: dep_real x GDP deflator).  The profit rate uses the same price for the capital stock.
SPE_STRUCT_CAPITAL=USER_COST
    Firm gross investment = max(0, depreciation + phi_e x (K* - K)) x firm share.  K* = min(capital at which the marginal
    product equals the base-year user cost, capital needed for expected demand).  K* moves with the relative price of
    capital goods.  phi_e and u_star are the engine's own values.  The base capital-output ratio is the calibration point
    of the production function (capital scope reference / 580 = 3.66).  The engine's older constant vK (2.84) belongs to
    an earlier capital series and is not used here.  No profit gate (the
    user-cost condition is the profitability test).  SPE_STRUCT_CAPITAL_RATIO scales the base ratio (sensitivity).
    The consumption-to-replacement transfer targets this replacement order instead of full depreciation.
SPE_STRUCT_PRICE=<kappa>
    The demand-pull term 0.04 x min(0.2, gap) is replaced by kappa x min(0.3, gap).  The exogenous external path,
    inertia, cost, productivity and shock terms are unchanged.  The same extra inflation also raises the capital-goods price.
SPE_STRUCT_EXPORT_ELAST=<epsilon>
    Export orders = common real path x (domestic price / external reference price)^(-epsilon).
SPE_STRUCT_ALLOC=SYMMETRIC | SYMMETRIC_ALL
    Discretionary government purchases (supplies and public capital) are ordered only at the private fill ratio of the
    previous accepted year; the rest is not ordered, not accrued and not paid.  Statutory in-kind medical and care stay
    in full under SYMMETRIC; SYMMETRIC_ALL also scales them (sensitivity).
"""
import sys
from pathlib import Path

stage = Path(sys.argv[1])
path = stage / "AgentYear.py"
source = path.read_text()
if "SPE_STRUCT_" in source:
    raise ValueError("already patched")


def replace(old, new):
    global source
    if source.count(old) != 1:
        raise ValueError(("unexpected source", old, source.count(old)))
    source = source.replace(old, new)


# ---- behaviour engine (runtime text patches, applied after the existing ones)
replace('    ns=dict(vars(behavior_run),', '''    st_cfc = os.getenv("SPE_STRUCT_CFC", "")
    st_cap = os.getenv("SPE_STRUCT_CAPITAL", "")
    st_eps = float(os.getenv("SPE_STRUCT_EXPORT_ELAST", "0") or 0)
    st_ratio = float(os.getenv("SPE_STRUCT_CAPITAL_RATIO", "1") or 1)
    if st_cfc not in ("", "REPLACEMENT_COST") or st_cap not in ("", "USER_COST") or not 0 <= st_eps <= 2 or not .7 <= st_ratio <= 1.3:
        raise ValueError("SPE_STRUCT switch out of range")
    if st_cfc:
        src=exact_patch(src, 'dep_nom = float(iv["depreciation"]) * defl', 'dep_nom = float(iv["depreciation"]) * float(iv.get("native_investment_quote", defl))')
        src=exact_patch(src, 'r_e = (os_nfc + os_fin) / (float(iv["capital_open"]) * defl)', 'r_e = (os_nfc + os_fin) / (float(iv["capital_open"]) * float(iv.get("native_investment_quote", defl)))')
    if st_cap:
        src=exact_patch(src, 'repl_w = dep_real * (cs["NFC"] + cs["FIN"]); exp_w = bp["phi_e"] * self.vK * max(0.0, Yexp - bp["u_star"] * defl_cap) * psi',
                        'repl_w, exp_w, ks_, kd_, v_ = STRUCT_ORDERS(st, self.vK, float(iv["capital_open"]), defl_cap, Yexp, dep_real, cs["NFC"] + cs["FIN"], float(iv.get("native_investment_quote", defl)) / defl, bp); d.update(STRUCT_k_supply=ks_, STRUCT_k_demand=kd_, STRUCT_ratio=v_)')
        src=exact_patch(src, 'dep_real*iv.get("native_investment_quote",defl),', 'd["F_repl_wanted"],')
    if st_eps:
        src=exact_patch(src, "X = EXPORT_REAL(t, self.x_ratio)*defl", "X = EXPORT_REAL(t, self.x_ratio)*STRUCT_EXPORT(t, defl)*defl")
    def struct_orders(st, vk, K, cap, yexp, dep, share, rel, bp):
        import Growth  # capital scope reference: the capital at which the production function gives 580
        v0 = Growth.INITIAL_CAPITAL / 580.0
        if not 3.0 < v0 < 4.5:
            raise ValueError(("unexpected capital reference", v0))
        rel0 = st.setdefault("struct_rel0", rel)
        v = v0 * st_ratio * rel0 / rel
        ks = K * (v * cap / K) ** (1.0 / (1.0 - .35))
        kd = v * yexp / bp["u_star"]
        gross = max(0.0, (dep + bp["phi_e"] * (min(ks, kd) - K)) * share)
        return min(dep * share, gross), max(0.0, gross - dep * share), ks, kd, v
    def struct_export(t, price):
        import json
        ref = float(json.loads(os.environ["SPE_RISK_OPTIONS"])["b103_external_reference"])
        return (price / ((600.0 / 580.0) * (1.0 + ref) ** (t - 2026))) ** (-st_eps)
    ns=dict(vars(behavior_run),STRUCT_ORDERS=struct_orders,STRUCT_EXPORT=struct_export,''')

# ---- price path
replace('    price=DomesticPricePath(opts["b4_inputs"]["b7"])\n',
        '''    price=DomesticPricePath(opts["b4_inputs"]["b7"])
    struct_level=1.0
    if os.getenv("SPE_STRUCT_PRICE"):
        from StructPrice import StructPricePath
        price=StructPricePath(opts["b4_inputs"]["b7"], float(os.environ["SPE_STRUCT_PRICE"]))
''')
replace('            opening.reprice(caprow,capital_contract)\n',
        '''            if os.getenv("SPE_STRUCT_PRICE"):
                struct_level *= math.exp(ps["struct_extra_log"])
                investment_quote *= struct_level
                capital_contract = dict(capital_contract, contract_price=capital_contract["contract_price"]*struct_level)
            opening.reprice(caprow,capital_contract)
''')

# ---- government purchases under capacity shortage
replace('                ratio=sum(v["transfer_out"] for v in rules.values())/sum(v["transfer_in"] for v in rules.values())\n',
        '''                struct_cut=0.0; struct_fill=1.0
                if os.getenv("SPE_STRUCT_ALLOC"):
                    mode_=os.environ["SPE_STRUCT_ALLOC"]
                    if mode_ not in ("SYMMETRIC","SYMMETRIC_ALL"):
                        raise ValueError("SPE_STRUCT_ALLOC")
                    fill_=state.rows[-1].get("RAT_scale",1.0)
                    struct_fill=1.0 if not fill_==fill_ else min(1.0,max(0.0,float(fill_)))
                    for scope_,v in rules.items():
                        social_=scope_=="SOCIAL_SECURITY"
                        if social_ and mode_!="SYMMETRIC_ALL":
                            continue
                        if v["supplies"]>0:
                            struct_cut+=(1.0-struct_fill)*v["supplies"]; v["supplies"]*=struct_fill
                        gross_=v["depreciation"]+v["net_fixed_capital"]
                        if gross_>0:
                            struct_cut+=(1.0-struct_fill)*gross_; v["net_fixed_capital"]=struct_fill*gross_-v["depreciation"]
                        if social_:
                            for key_ in ("medical","care"):
                                if v[key_]>0:
                                    struct_cut+=(1.0-struct_fill)*v[key_]; v[key_]*=struct_fill
                struct_box=(struct_cut,struct_fill)
                ratio=sum(v["transfer_out"] for v in rules.values())/sum(v["transfer_in"] for v in rules.values())
''')
# carry the amounts with the trial so that the accepted year reads its own values
replace('                if recon_private:   # M24aj (default OFF)\n',
        '''                if os.getenv("SPE_STRUCT_ALLOC"):
                    iv["struct_cut"],iv["struct_fill"]=struct_box
                if recon_private:   # M24aj (default OFF)
''')
# unexecuted government orders are part of desired demand (price signal and record), not of the output target
replace('            opening.close(caprow,(),max(real_volume,desired_volume),real_volume,native_trace)\n',
        '''            if os.getenv("SPE_STRUCT_ALLOC"):
                struct_done=float(trial.I.loc[year,"struct_cut"])
                desired_volume+=(1.0-trial.m_ratio)*struct_done/d
                row.update(STRUCT_gov_fill=float(trial.I.loc[year,"struct_fill"]), STRUCT_gov_unexecuted=struct_done)
            opening.close(caprow,(),max(real_volume,desired_volume),real_volume,native_trace)
''')
path.write_text(source)

(stage / "StructPrice.py").write_text('''"""DomesticPricePath with the demand-pull term replaced by kappa x min(0.3, max(0, gap)).  Research only."""
import math

from Price import DomesticPricePath


class StructPricePath(DomesticPricePath):
    def __init__(self, settings, kappa):
        super().__init__(settings)
        if not 0.0 <= kappa <= 0.5:
            raise ValueError("SPE_STRUCT_PRICE out of range")
        self.kappa = kappa
        self.previous_extra = 0.0

    def begin(self, year, base):
        prev, inertia_prev = self.price, self.previous_inflation
        state = super().begin(year, base)
        if year == 2026:
            state["struct_extra_log"] = 0.0
            return state
        gap = max(0.0, self.signed_gap)
        demand = self.kappa * min(.30, gap)
        domestic = state["domestic_log_inflation"] - state["demand_log_inflation"] + demand
        shock_log = math.log1p(state["shock_pp"] / math.exp(domestic))
        rate = domestic + shock_log
        current = prev * math.exp(rate)
        relative = state["contract_price"] / current
        # extra inflation relative to the engine's rule, including its own inertia carry-over (applied to capital goods too)
        extra = demand - state["demand_log_inflation"] + .25 * self.previous_extra
        self.previous_extra = extra
        state.update(adjusted_deflator=current, demand_log_inflation=demand, domestic_log_inflation=domestic,
                     shock_log_inflation=shock_log, log_inflation=rate, consumption_price=current, investment_price=current,
                     recovery_price=current, wage_reset_factor=relative ** .5 if self.real_feedback else 1.0,
                     finance_price_factor=(1.0 + relative) * .5 if self.real_feedback else 1.0, struct_extra_log=extra)
        self.price = current
        self.previous_inflation = rate
        return state
''')
print("patched", path)
