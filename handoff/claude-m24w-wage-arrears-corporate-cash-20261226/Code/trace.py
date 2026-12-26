import sys, pandas as pd
pd.set_option('display.width',300)
R='/home/claude/m22w/run-x/runs/'
Y=[2036,2038,2039,2040,2041,2042,2043,2045,2050,2055]
for t in sys.argv[1:]:
    d=R+'X_'+t
    L=pd.read_csv(d+'/ledger.csv'); w=L[(L['item']=='wage')&(L.payer=='NFC')].groupby('year')[['accrued','paid']].sum()
    k=pd.read_csv(d+'/Kernel_ON_Annual.csv').set_index('year'); c=pd.read_csv(d+'/Corporate_Funding_Plan.csv').set_index('year')
    cr=pd.read_csv(d+'/Credit_Annual.csv').set_index('year'); ca=pd.read_csv(d+'/Cash_Annual.csv').set_index('year')
    x=pd.DataFrame(dict(wage_unpaid=w.accrued-w.paid, HH_cons=k.HH_consumption, HH_disp=k.HH_disposable,
      op_cash=c.operating_cash, own=c.investment_self_funds, invest=c.investment, req=c.credit_request, appr=c.credit_approval, exe=c.credit_executed,
      principal=cr.principal_nfc, loans=cr.loans_nfc_close, liq=cr.cap_liquidity, nfc_dep=c.deposit_close, it=ca.iterations)).loc[Y]
    g=pd.read_csv(d+'/Kernel_ON_Annual.csv').set_index('year')
    gdpc=[c_ for c_ in ('real_gdp','RAT_real_gdp','GDP_real') if c_ in g]
    u=(w.accrued-w.paid)
    print('====',t,'wage unpaid cum 2027-55 %.1f; cons cum %.1f'%(u.loc[2027:].sum(), k.HH_consumption.loc[2027:2055].sum()), 'maxit',int(ca.iterations.max()), 'years',len(ca))
    print(x.T.round(1).to_string())
