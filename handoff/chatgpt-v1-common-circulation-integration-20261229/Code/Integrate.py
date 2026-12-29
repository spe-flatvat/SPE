"""Apply default-off research changes after the fixed Claude overlay."""
from pathlib import Path
import sys

root = Path(sys.argv[1])

def edit(name, old, new):
    p = root / name
    source = p.read_text()
    if source.count(old) != 1:
        raise ValueError((name, old))
    p.write_text(source.replace(old, new))

edit("NativeROWFunding.py", '("", "CA") or (RESEARCH_FA and not FA)',
     '("", "CA", "ORDERS") or (RESEARCH_FA and not FA)')
edit("NativeROWFunding.py", '        if RESEARCH_FA:\n            limit = max(limit, opening.get("row_ca_prior", 0.))',
     '        if RESEARCH_FA == "CA":\n            limit = max(limit, opening.get("row_ca_prior", 0.))')
edit("NativeROWFunding.py", '        if HH_DEMAND == "WITHIN":', '''        if RESEARCH_FA == "ORDERS":
            if HH_DEMAND != "WITHIN":
                raise ValueError("ORDERS requires separately observed household intent")
            quota = dict(bids)
            wish = max(0., opening.get("hh_foreign_demand_prior", 0.))
            # Retain the calibrated institutional bid as an order proxy. The additional
            # household order competes for actual settlement cash, not a GDP quota.
            bids["HH"] += HH_PASS * max(0., min(wish, free_by["HH"]) - bids["HH"])
            limit = fsum(bids.values())
            within = (("hh_demand_prior", wish), ("fa_limit", limit),
                      ("hh_quota_bid", quota["HH"]), ("hh_bid", bids["HH"]),
                      ("nfc_quota_bid", quota["NFC"]), ("nfc_bid", bids["NFC"]),
                      ("fin_quota_bid", quota["FIN"]), ("fin_bid", bids["FIN"]))
        elif HH_DEMAND == "WITHIN":''')
edit("NativeROWFunding.py", '    if RESEARCH_FA:\n        surplus =', '    if RESEARCH_FA == "CA":\n        surplus =')
edit("NativeBankIncome.py", '        self.years.append(dict(year=year, fin_profit=fin["entrepreneurial_profit"],',
     '''        self.last.update(earnings=k["retention_for_equity"] + k["dividends_declared"],
                         cash=k.get("fin_cash_before_dividend", 0.),
                         liquidity=max(0., k["reserves_close"] - parameters["liq_min"] * k["deposits_close"]))
        self.years.append(dict(year=year, fin_profit=fin["entrepreneurial_profit"],''')
edit("Enterprise.py", '    if mode == "NOARREAR":', '''    if mode == "CAPACITY":
        cap = 0.0
        if prior is not None and prior["year"] == year - 1:
            # Provision already entered accepted equity. Legacy payables use cash
            # first, without charging equity a second time.
            cap = max(0., min(prior["earnings"],
                              prior["equity"] - k_min * prior["assets"],
                              min(prior["cash"], prior["liquidity"]) - prior["payable"]))
        RETAIN[year] = 0.
        RULE_LOG[year] = dict(year=year, rule=mode, declaration_cap=cap, retained=0.)
        return 0.
    if mode == "NOARREAR":''')
edit("Enterprise.py", '            fin_retained = share * profile["dividends_declared"]',
     '''            if os.getenv("SPE_RESEARCH_DIV_RULE") == "CAPACITY":
                fin_retained = max(0., profile["dividends_declared"] - RULE_LOG[year]["declaration_cap"])
            else:
                fin_retained = share * profile["dividends_declared"]''')
