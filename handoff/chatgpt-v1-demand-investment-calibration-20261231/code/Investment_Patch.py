"""Apply the opt-in demand and investment experiment after Claude's structural patch."""
from pathlib import Path
import sys

stage = Path(sys.argv[1])
agent = stage / "AgentYear.py"
source = agent.read_text()


def replace(old, new):
    global source
    if source.count(old) != 1:
        raise ValueError(f"Expected one match for {old!r}")
    source = source.replace(old, new)


replace(
    '    if st_cfc not in ',
    '''    demand_weight = float(os.getenv("SPE_DEMAND_INVESTMENT_WEIGHT", "0"))
    if not 0 <= demand_weight <= 1 or demand_weight and st_cap != "USER_COST":
        raise ValueError("Demand investment requires USER_COST and a weight in [0, 1]")
    from InvestmentResponse import target as response_target
    if st_cfc not in ''',
)
replace(
    'STRUCT_ORDERS(st, self.vK,',
    'STRUCT_ORDERS(st, iv.get("research_investment_signal"), self.vK,',
)
replace('def struct_orders(st, vk,', 'def struct_orders(st, signal, vk,')
replace(
    '        gross = max(0.0, (dep + bp["phi_e"] * (min(ks, kd) - K)) * share)',
    '''        legacy_target = min(ks, kd)
        capital_target, trace = response_target(
            signal, demand_weight, legacy_target, K, cap, yexp, v, bp["u_star"], ks
        )
        gross = max(0.0, (dep + bp["phi_e"] * (capital_target - K)) * share)''',
)
replace(
    'return min(dep * share, gross), max(0.0, gross - dep * share), ks, kd, v',
    'return min(dep * share, gross), max(0.0, gross - dep * share), ks, kd, v, trace',
)
replace('repl_w, exp_w, ks_, kd_, v_ =', 'repl_w, exp_w, ks_, kd_, v_, itrace =')
replace('STRUCT_ratio=v_)', 'STRUCT_ratio=v_); d.update(itrace)')
replace(
    '            cap=caprow["capacity"]; dep=Growth.DEPRECIATION*opening.capital',
    '''            cap=caprow["capacity"]; dep=Growth.DEPRECIATION*opening.capital
            investment_signal = None
            if float(os.getenv("SPE_DEMAND_INVESTMENT_WEIGHT", "0")):
                prior = annual[-1]
                investment_signal = (
                    prior.get("research_realized_volume", prior["real_gdp"]),
                    prior.get("research_desired_volume", prior["real_gdp"]),
                    prior["capacity"],
                    (prior["os_nfc"] + prior["os_fin"]) /
                    (prior["capital_open"] * prior.get("capital_price", prior["defl"])),
                    (annual[0]["os_nfc"] + annual[0]["os_fin"]) /
                    (annual[0]["capital_open"] * annual[0]["defl"]),
                )''',
)
replace(
    '                iv["policy_merchant_price_factor"]',
    '''                if investment_signal is not None:
                    iv["research_investment_signal"] = investment_signal
                iv["policy_merchant_price_factor"]''',
)
replace(
    '            opening.close(caprow,(),max(real_volume,desired_volume),real_volume,native_trace)',
    '''            if investment_signal is not None:
                row.update(research_realized_volume=real_volume, research_desired_volume=desired_volume)
            opening.close(caprow,(),max(real_volume,desired_volume),real_volume,native_trace)''',
)
compile(source, str(agent), "exec")
agent.write_text(source)
