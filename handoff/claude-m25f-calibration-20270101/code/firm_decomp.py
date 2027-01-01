"""Annual firm-investment identity (constant prices):
investment = renewal + adjustment + reconstruction order + expansion wanted - undelivered."""
import pandas as pd


def firm(run, firm_on):
    k = pd.read_csv(run / "Kernel_ON_Annual.csv").set_index("year")
    k = k[(k.index >= 2027) & (k.index <= 2055)]
    r = pd.read_csv(run / "Risk_Events.csv").set_index("year").reindex(k.index) if (run / "Risk_Events.csv").exists() else None
    q = k.capital_price

    def col(frame, name):
        if frame is None or name not in frame:
            return pd.Series(0.0, index=k.index)
        return pd.to_numeric(frame[name], errors="coerce").fillna(0.0)

    d = pd.DataFrame(index=k.index)
    d["investment"] = k.capital_firm_real
    d["recon_order"] = col(r, "private_recon_order_nominal") / q
    d["recon_delivered"] = col(r, "private_recon_delivered_real")
    d["expansion_wanted"] = col(k, "F_exp_wanted") / q
    d["wanted"] = k.F_repl_wanted / q + d.expansion_wanted
    d["ordinary_wanted"] = d.wanted - d.recon_order - d.expansion_wanted
    d["renewal"] = k.m25e_B_dep if firm_on else k.D_business_share * k.depreciation_real
    d["adjustment"] = d.ordinary_wanted - d.renewal
    d["undelivered"] = d.wanted - d.investment
    d["ordinary_investment"] = d.investment - d.recon_delivered
    d["damage"] = col(r, "applied_damage_real")
    d["repair"] = col(r, "applied_repair_real")
    d["dwelling_damage"] = col(k, "m25e_H_damage")
    d["quote"] = q
    return d
