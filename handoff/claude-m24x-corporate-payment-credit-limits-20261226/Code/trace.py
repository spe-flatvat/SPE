import sys, pandas as pd
R='/home/claude/m22w/run-x/runs'   # run directory of this environment
for t in sys.argv[1:]:
    rd=lambda f: pd.read_csv(f'{R}/X_{t}/{f}.csv',low_memory=False)
    c=rd('Credit_Annual').set_index('year'); k=rd('Kernel_ON_Annual').set_index('year'); v=rd('Volume_Measure_Annual').set_index('year')
    e=rd('enterprise_profit'); e=e[e.sector=='NFC'].set_index('year'); L=rd('ledger'); ca=rd('Cash_Annual')
    w=L[(L['item']=='wage')&(L.payer=='NFC')]; u=(w.groupby('year').accrued.sum()-w.groupby('year').paid.sum())
    y=range(2027,2056)
    inv=k.NFC_capex.reindex(y)
    print(f"== {t}: rGDP {v.real_gdp_constant_price.reindex(y).sum():.0f} nC {k.HH_consumption.reindex(y).sum():.0f} unpaid {u.reindex(y).sum():.0f} inv {inv.sum():.0f} div {e.explicit_dividend_paid.reindex(y).sum():.0f} loans55 {c.loans_nfc_close.loc[2055]:.0f} res55 {c.reserves_close.loc[2055]:.0f} maxit {ca.iterations.max()} inv<50 {[i for i in y if inv[i]<50][:1]} liq<1 {[i for i in y if c.cap_liquidity[i]<1][:1]}")
    yy=[2040,2045,2048,2050,2052,2055]
    print(pd.DataFrame(dict(inv=inv.loc[yy],capL=c.cap_liquidity.loc[yy],capB=c.cap_borrower_nfc.loc[yy],capC=c.cap_capital.loc[yy],appr=c.approved_nfc.loc[yy],loans=c.loans_nfc_close.loc[yy],loanarr=c.arrears_nfc_close.loc[yy],div=e.explicit_dividend_paid.loc[yy],unpaid=u.reindex(yy),why=c.bank_nfc_screen_reason.loc[yy].str[:12])).round(1).to_string())
