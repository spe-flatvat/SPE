"""Preserve fixed comparison rows and collect accepted native diagnostics."""
from pathlib import Path
import hashlib
import json
import re
import sys

import pandas as pd

runs, fixed, anchor_delivery, out = map(Path,sys.argv[1:])
prior = pd.read_csv(fixed/"Annual.csv",float_precision="round_trip")
assert len(prior)==1530 and prior.groupby("series").size().eq(30).all()
years = list(range(2026,2056))
policies = ["SQ","F","N3","N3_BOTH"]
checks, ids = [], []
books = {name: [] for name in ("Candidate_Liquidity","Bank_Annual","Insurance_Annual",
                               "Fiscal_Underwriting_Annual","Government_Bond_Entries","Reserve_Entries","BOJ_Annual")}
additions = []


def read(folder,name):
    return pd.read_csv(folder/(name+".csv"),float_precision="round_trip")


def check(series,label,values,tol=1e-8):
    v = pd.Series(values,dtype=float).abs()
    checks.append(dict(series=series,check=label,maximum=v.max(),tol=tol,
                       passed=bool(len(v) and v.notna().all() and (v<=tol).all())))


def add(name, series, frame):
    books[name].append(frame.reset_index(drop=False).assign(series=series)
                       if frame.index.name=="year" else frame.assign(series=series))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def identity(label, existing, replay):
    for name in sorted(set(existing)|set(replay)):
        a,b = existing.get(name),replay.get(name)
        ids.append(dict(check=label,file=name,first=a,second=b,passed=bool(a) and a==b))


def digests(folder, exclude_audit=False):
    return {p.name:digest(p) for p in folder.glob("*.csv")
            if not (exclude_audit and p.name in ("Underwriting_Candidates.csv","Underwriting_Accepted.csv"))}


keys = ["real_gdp","gdp_nominal","formation_real","hh_consumption_nominal","nominal_tax","gg_pb","gg_debt",
        "uncovered_need","bank_free_liquidity","bank_liquidity_needed","bank_liquidity_margin","bank_placement",
        "insurance_placement","frame_excess","market_unabsorbed","central_unraised"]
for policy in policies:
    for branch in ("ANCHOR","BS"):
        base = f"{policy}_{branch}"
        name = "UW_"+base
        run = runs/name
        raw = read(run,"Kernel_ON_Annual").set_index("year")
        assert raw.index.tolist()==years,name
        baseline = prior.query("series==@base").set_index("year")
        assert baseline.index.tolist()==years,base
        test = raw.assign(hh_consumption_nominal=raw.cash_delivery_household_consumption)
        scopes = read(run,"Native_Government_Scopes")
        test["uncovered_need"] = scopes.groupby("year").funding_uncovered.sum()
        v = baseline.copy()
        for k in keys[:8]:
            published = baseline[k].dropna()
            check(name,"fixed "+k,test.loc[published.index,k]-published,0.)
            v.loc[published.index,k] = test.loc[published.index,k]
        check(name,"GDP anchor",raw.loc[2026,["real_gdp","gdp_nominal"]]-[580.,600.],0.)

        candidates = read(run,"Underwriting_Candidates")
        assert len(candidates)==116 and not candidates.duplicated(["year","id"]).any()
        check(name,"candidate reserve budget",candidates.free_liquidity_before-candidates.liq_used-candidates.free_liquidity_after)
        check(name,"candidate equity budget",candidates.free_capital_before-candidates.cap_used-candidates.free_capital_after)
        gov = candidates[candidates.id.eq("GOV")].set_index("year")
        check(name,"bank amount independently reproduced",gov.approved-gov.pure_capacity_approval)
        m = read(run,"Underwriting_Accepted").set_index("year")
        assert m.index.tolist()==years[1:]
        check(name,"single annual accept",m.audit_commits-1,0.)
        check(name,"underwriting by purchaser",m.settled-m[["fin_actual","hh_actual","nfc_actual","ins_actual"]].sum(axis=1))
        check(name,"unraised need parts",m.unraised-m.above_frame-m.unabsorbed)
        check(name,"no new reserves via underwriting",m.reserves_added,0.)
        check(name,"no BOJ automatic placement",m.boj_underwriting,0.)
        check(name,"no automatic funding",m.automatic_funding,0.)
        check(name,"no BOP automatic filling",read(run,"Cash_Annual").bop_ca_financed,0.)
        cb = read(run,"BOJ_Annual")
        check(name,"no new BOJ supply",cb.new_reserves,0.)
        check(name,"no automatic BOJ placement",cb.automatic_underwriting,0.)
        journal = read(run,"Government_Bond_Entries")
        gov_bonds = journal.query("sector=='GOV' and instrument=='BOND' and side=='L'").groupby("year").delta.sum()
        check(name,"bond issuer counter-entry",m.settled-gov_bonds.reindex(m.index,fill_value=0.))
        shares = journal.query("instrument=='BOND' and side=='A'").groupby("year").delta.sum()
        check(name,"bond investor counter-entry",m.settled-shares.reindex(m.index,fill_value=0.))
        stocks = read(run,"Balance_Sheets")
        for ins in ("DEP","LOAN","BOND","FUND"):
            x = stocks[stocks.instrument.eq(ins)].groupby("year")[["close_asset","close_liability"]].sum()
            check(name,ins+" stock counterparty",x.close_asset-x.close_liability)
        p = read(run,"Insurance_Annual").set_index("year")
        check(name,"custody re-formation",p.custody_close-p.custody_open-p.coupon_paid+p.ins_actual)
        check(name,"insurer purchase within finite pool",(p.ins_actual-p[["investable","willing","custody_open"]].min(axis=1)).clip(lower=0.))
        check(name,"insurer entitlement counterparty",p.hh_entitlement-p.fund_liab)
        p["premium_cash_identified"] = p.premium_live.where(p.premium_live.ne(0.))
        p["benefit_cash_identified"] = p.benefit_live.where(p.benefit_live.ne(0.))
        p["principal_redemption_identified"] = None
        p["model_status"] = "CUSTODY_COUPON_AND_PRIMARY_LIVE"
        p = p.reindex(years)
        p.loc[2026,"model_status"] = "FIXED_OPENING_NO_LIVE_PLACEMENT"
        bank = read(run,"Credit_Annual").set_index("year").reindex(years)
        bank["real_gdp"] = raw.real_gdp
        bank["consumption_paid"] = raw.cash_delivery_household_consumption
        bank["formation_real"] = raw.formation_real
        bank["reserve_proxy_open_minus_close_prior"] = bank.reserves_open_proxy-bank.reserves_close.shift()
        book = read(run,"Sector_Book").query("sector=='BANK'")
        for ins,col,side in (("BOND","bonds","asset"),("LOAN","loans","asset"),("DEP","deposit_liabilities","liability")):
            book_col = book[book.instrument.eq(ins)].set_index("year")[side]
            bank["sector_"+col+"_close"] = book_col
            bank["sector_"+col+"_open"] = book_col.shift()
        f = read(run,"Kernel_ON_Fiscal")
        central = f[f.scope.eq("CENTRAL")].set_index("year")
        gg = f[f.scope.eq("GENERAL_GOVERNMENT")].set_index("year")
        for fld in ("debt_open","debt_close","pb","interest_paid","interest_received","uncovered_need"):
            central["gg_"+fld] = gg[fld].combine_first(central[fld] if fld=="debt_open" else pd.Series(dtype=float))
        # GG debt opening is the sum over the live scopes. The aggregate row may omit it.
        central["gg_debt_open"] = f[~f.scope.eq("GENERAL_GOVERNMENT")].groupby("year").debt_open.sum(min_count=1)
        central["gg_net_interest"] = central.gg_interest_paid-central.gg_interest_received
        central["nominal_gdp"] = raw.gdp_nominal
        check(name,"fixed issuance frame",central.frame_cap_nominal-central.nominal_gdp*.06569993)
        fiscal = central.join(m.drop(columns=["frame"],errors="ignore"),rsuffix="_market")
        fiscal = fiscal.join(gov[["requested","approved","reason","free_liquidity_before","required_liquidity","liquidity_margin"]].add_prefix("bank_"))
        fiscal["status"] = fiscal["audit_commits"].map({1.:"COMMITTED"}).fillna("FIXED_ANCHOR_NO_LIVE_PLACEMENT")
        extra = {"bank_free_liquidity":gov.free_liquidity_before,"bank_liquidity_needed":gov.required_liquidity,
                 "bank_liquidity_margin":gov.liquidity_margin,"bank_placement":m.fin_actual,"insurance_placement":m.ins_actual,
                 "frame_excess":m.above_frame,"market_unabsorbed":m.unabsorbed,"central_unraised":m.unraised}
        for k,x in extra.items():
            v[k] = x
        v["series"],v["comparator"],v["origin"] = name,base,"NATIVE_UNDERWRITING_AUDIT"
        additions.append(v.reset_index())
        for k,x in (("Candidate_Liquidity",candidates),("Bank_Annual",bank),("Insurance_Annual",p),
                    ("Fiscal_Underwriting_Annual",fiscal),("Government_Bond_Entries",journal),
                    ("Reserve_Entries",read(run,"Bank_Reserve_Entries")),("BOJ_Annual",cb)):
            add(k,name,x)
        if policy=="SQ":
            previous = "SQ_OFF_FIXED" if branch=="ANCHOR" else "SQ_BS_OFF"
            if (runs/previous/"Kernel_ON_Annual.csv").is_file():
                identity(name+"_BASE_BYTES",digests(runs/previous),digests(run,True))

for name,parts in books.items():
    pd.concat(parts,ignore_index=True).to_csv(out/(name+".csv"),index=False)

all_data = pd.concat([prior,*additions],ignore_index=True)
assert len(all_data)==1770 and not all_data.duplicated(["series","year"]).any()
all_data.to_csv(out/"Annual.csv",index=False)
back = read(out,"Annual")
pd.testing.assert_frame_equal(back.iloc[:1530][prior.columns],prior,check_exact=True,check_dtype=False)
html = (fixed/"Comparison_Standalone.html").read_text()
columns = json.loads(re.search(r"Object\.fromEntries\((\[.*?\])\.map",html)[1])
labels = dict(zip(keys[8:],["銀行の自由流動性","銀行の必要流動性","銀行の流動性余裕","銀行引受",
                           "保険・年金引受","制度枠超過","枠内未消化","中央未充足"]))
columns = list(dict.fromkeys([*columns,*labels]))
payload = all_data[columns].to_json(orient="values",double_precision=15,force_ascii=False)
line = "const data="+payload+".map(row=>Object.fromEntries("+json.dumps(columns,ensure_ascii=False)+".map((key,i)=>[key,row[i]])));\n"
html,n = re.subn(r"const data=.*?;\n",lambda _:line,html,count=1)
assert n==1
html = re.sub(r"<header>.*?</header>","""<header><h1>SPE 金融主体の国債引受と流動性</h1>
<p>2026–2055年、C−0.5%平時。固定51系列と引受判定を記録した8系列。単位は兆円。</p>
<p>引受・流動性の新規列は、年次引受が実行される2027年以降。欠損は「—」。</p></header>""",html,count=1,flags=re.S)
html = html.replace("r.origin==='GOV_NONCASH_IMPORT'","r.origin==='NATIVE_UNDERWRITING_AUDIT'")
html = html.replace("const names={","const names="+json.dumps(labels,ensure_ascii=False)[:-1]+",")
assert not re.search(r'<(?:script|img)[^>]+src=|<link\b',html)
pd.testing.assert_frame_equal(pd.DataFrame(json.loads(payload),columns=columns).fillna(float("nan")),back[columns],
                              check_dtype=False,atol=1e-12,rtol=1e-12)
(out/"Comparison_Standalone.html").write_text(html)

replays = read(anchor_delivery,"Byte_Identity").query("comparison=='OFF'").set_index("file").first_sha256.to_dict()
identity("FIXED_OFF",replays,digests(runs/"UW_OFF"))
identity("REPRESENTATIVE_REPEAT",digests(runs/"UW_N3_BOTH_ANCHOR"),digests(runs/"UW_REPEAT"))
m = pd.DataFrame(ids)
m.to_csv(out/"Byte_Identity.csv",index=False)

pairs,summaries = [],[]
fiscal = read(out,"Fiscal_Underwriting_Annual").set_index(["series","year"])
for p in policies:
    a,b = (fiscal.loc[f"UW_{p}_{s}"] for s in ("ANCHOR","BS"))
    cols = """gg_debt_open gg_debt_close gg_pb gg_net_interest gg_uncovered_need frame_cap_nominal
              above_frame unabsorbed unraised settled fin_actual hh_actual nfc_actual ins_actual""".split()
    q = a[cols].add_prefix("anchor_").join(b[cols].add_prefix("bs_")).join((a[cols]-b[cols]).add_prefix("delta_"))
    q["delta_debt_flow"] = q.delta_gg_debt_close-q.delta_gg_debt_open
    q["from_primary_balance"] = -q.delta_gg_pb
    q["from_net_interest"] = q.delta_gg_net_interest
    q["from_uncovered"] = -q.delta_gg_uncovered_need
    q["from_other_funding"] = q.delta_debt_flow-q[["from_primary_balance","from_net_interest","from_uncovered"]].sum(axis=1,min_count=3)
    q["central_uncovered_parts_residual"] = q.delta_unraised-q.delta_above_frame-q.delta_unabsorbed
    q["holder_parts_residual"] = q.delta_settled-q[["delta_fin_actual","delta_hh_actual","delta_nfc_actual","delta_ins_actual"]].sum(axis=1,min_count=4)
    check(p,"central uncovered decomposition",q.loc[2027:,"central_uncovered_parts_residual"])
    check(p,"holder decomposition",q.loc[2027:,"holder_parts_residual"])
    roll = q.delta_gg_debt_close.iloc[0]+q.delta_debt_flow.loc[2027:].cumsum()
    check(p,"debt gap including starting stock",q.delta_gg_debt_close.loc[2027:]-roll)
    pairs.append(q.reset_index().assign(policy=p))
    z=q.loc[2027:]
    summaries.append(dict(policy=p,opening_gap=q.delta_gg_debt_close.iloc[0],gap_2055=q.delta_gg_debt_close.iloc[-1],
                          gap_change_2044_2048=q.loc[2044:2048,"delta_debt_flow"].sum(),
                          **{k:z[k].sum() for k in ["from_primary_balance","from_net_interest","from_uncovered","from_other_funding",
                              "delta_above_frame","delta_unabsorbed","delta_unraised","delta_fin_actual","delta_ins_actual","delta_hh_actual","delta_nfc_actual"]}))
pd.concat(pairs,ignore_index=True).to_csv(out/"Debt_Gap_Annual.csv",index=False)
pd.DataFrame(summaries).to_csv(out/"Debt_Gap_Summary.csv",index=False)
checks = pd.DataFrame(checks)
checks.to_csv(out/"Checks.csv",index=False)
print(checks.groupby("passed").size().to_string())
print(checks[~checks.passed].to_string(index=False))
print(m.groupby("check").passed.agg(["sum","count"]).to_string())
assert checks.passed.all() and m.passed.all()
