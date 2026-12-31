import sys
from pathlib import Path
import pandas as pd
R = Path(sys.argv[1])
def rd(r, f): return pd.read_csv(R / f'X_{r}' / f'{f}.csv').set_index('year')
for r in sys.argv[2:]:
    if not (R / f'X_{r}' / 'Credit_Annual.csv').exists():
        print(r, 'not ready'); continue
    c = rd(r, 'Credit_Annual').loc[2027:]; k = rd(r, 'Kernel_ON_Annual').loc[2027:]; e = rd(r, 'External_Finance_Annual').loc[2027:]; f = rd(r, 'ROW_Funding').loc[2027:]
    rej = c.index[(c.demand_nfc > 1e-6) & (c.executed_nfc <= 1e-6)]
    neg = c.index[c.signed_operating_cash < 0]
    end = c.index.max()
    print(f'{r:6s} rej_first {min(rej) if len(rej) else None} n {len(rej)} refused {float((c.demand_nfc-c.executed_nfc).clip(lower=0).sum()):.0f} opneg_first {min(neg) if len(neg) else None} | {end}: claim {e.closing_export_claim[end]:.0f} fxface {f.fx_face[end]:.0f} capR {c.capital_ratio[end]:.3f} liqR {c.liquidity_ratio[end]:.2f} inv {k.capital_firm_real[end]:.1f} gdp {k.real_volume[end]:.1f} cap {k.capacity[end]:.1f} P {k.defl[end]:.2f} gov {k.gg_debt[end]:.0f} arr {c.arrears_nfc_close.max():.0f} bondover {float((f.coupon_overdue+f.principal_overdue).max()):.1f} sumgdp {k.real_volume.sum():.0f}')
