"""Run N3 fiscal comparison under the fixed SQ rules and GFS perimeter."""
import argparse
from collections import Counter
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import subprocess
import tempfile

from Inputs import ATTR, DYN, DYN_DIR, H, RED, RED_DIR, recover
from Policy import REFERENCE, apply

PIN = "885c108000d765dfc755d2acf5a9ec406c879e24"
SQ = "f6861604ce1107a42247b6407b877f704798c744"
F = "1239343bd128b60ecdb3ed646df88c48b739363f"
RUNTIME = "a6387536959966f1e5a027286065fcb9355439e5"
SQ_DIR = H+"sq-fiscal-completion-20261126/"
F_DIR = H+"f-common-fiscal-20261129/"
KEY = (2026,2030,2035,2040,2043,2045,2055)
SCOPES = ("CENTRAL","LOCAL","SOCIAL_SECURITY","GENERAL_GOVERNMENT")
GG = SCOPES[-1]
METRICS = ("income_tax","corporate_tax","consumption_tax","other_tax","social_contributions",
           "other_revenue","cash_benefits","medical","other_consumption","capital_formation",
           "other_primary_expense","transfer_in","transfer_out","primary_revenue","primary_expenditure",
           "pb","balance","net_interest","conditional_net_issuance","conditional_debt","conditional_assets",
           "conditional_uncovered_accrual_need","pb_pct_gdp","balance_pct_gdp")
COMP = ("primary_revenue","primary_expenditure","pb","balance","net_interest","conditional_debt",
        "conditional_assets","conditional_net_issuance","conditional_uncovered_accrual_need","pb_pct_gdp",
        "balance_pct_gdp","conditional_debt_pct_gdp","conditional_assets_pct_gdp")
FIN = {
    "cash_debt_redemption_trn":"PRINCIPAL_REDEMPTION",
    "assumed_gross_issue_trn":"GROSS_ISSUE",
    "assumed_gross_redemption_trn":"GROSS_REDEMPTION",
    "new_cash_borrowing_trn":"NEW_NET_CREDIT",
    "asset_addition_trn":"FINANCIAL_ASSET_ACQUISITION",
    "asset_draw_trn":"FINANCIAL_ASSET_DISPOSAL",
    "other_asset_sale_trn":"OTHER_ASSET_DISPOSAL",
    "debt_end_trn":"DEBT_STOCK",
    "assets_end_trn":"CASH_ASSET_STOCK",
    "interest_trn":"NET_INTEREST",
    "SFA_trn":"STOCK_FLOW_ADJUSTMENT",
    "SFA_remaining_adjustment_trn":"STOCK_FLOW_ADJUSTMENT",
    "SFA_cash_need_trn":"UNASSIGNED_SFA_TIMING",
}


def number(value):
    return None if value in (None,"","N/A") else float(value)


def accounting_metric(row, metric):
    direct = number(row.get(metric))
    if direct is not None:
        return direct
    # The fixed SQ export carries the underlying booked primary components.
    if metric=="cash_benefits":
        return float(row["pension"])+float(row["other_benefits"])
    if metric=="other_consumption":
        return float(row["payroll"])+float(row["supplies"])
    if metric=="capital_formation":
        return number(row.get("gross_fixed_capital"))
    if metric=="other_primary_expense":
        return float(row["other_expense"])+float(row["care"])+max(float(row["other_nonfinancial"]),0.)
    return None


def key(row):
    return row["condition"],int(row["year"]),row["scope"]


def load_csv(path):
    with path.open(encoding="utf-8",newline="") as stream:
        return list(csv.DictReader(stream))


def hook(source, old, new):
    if source.count(old)!=1:
        raise ValueError("Fixed SQ source hook mismatch: "+old)
    return source.replace(old,new)


def write_json(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


def execute(root,out,work):
    work.mkdir()
    out.mkdir(parents=True,exist_ok=True)
    checks = Counter()
    receipts = {}

    def ck(name, value):
        if not value:
            raise ValueError(f"{name}: failed after {checks[name]} checks")
        checks[name] += 1

    def near(name, left, right, tolerance=4e-7):
        if not math.isclose(left,right,abs_tol=tolerance,rel_tol=1e-11):
            raise ValueError((name,left,right))
        checks[name] += 1

    def load(pin,path):
        data = subprocess.check_output(["git","-C",str(root),"show",pin+":"+path])
        receipts[pin,path] = dict(commit=pin,path=path,bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
        return data

    def read(pin,path):
        return list(csv.DictReader(io.StringIO(load(pin,path).decode("utf-8-sig"))))

    for pin,directory in ((SQ,SQ_DIR),(F,F_DIR),(DYN,DYN_DIR),(RED,RED_DIR),
                          (RUNTIME,H+"sq-common-fiscal-20261126/")):
        for item in json.loads(load(pin,directory+"Custody.json"))["files"]:
            path = item["path"]
            load(pin,path)
            ck("prior_custody_fixed_bytes",all(receipts[pin,path][k]==item[k] for k in ("bytes","sha256")))
    for path in ("policies/New3linesPolicies.md","specifications/SimulationSpecification_v6_Annex.md",
                 H+"n3-common-fiscal-request-20261129/SPE_Work_N3_Common_Fiscal_Integration_Request_20261129.md",
                 ATTR,H+"n3-central-local-funding-accounts-20261122/N3_Central_Local_Official_Account_Map.csv",
                 H+"n3-central-local-funding-accounts-20261122/N3_Central_Local_Cash_Asset_Inventory.csv",
                 H+"n3-central-local-funding-accounts-20261122/Transfer_Consolidation_Algebra.csv",
                 H+"n3-financing-authority-feasibility-20261123/N3_Central_Local_Financing_Legal_Authority_Map.csv",
                 H+"n3-policy-gi-executor-financing-mapping-20261123/N3_GI_Executor_Financing_Eligibility_Map.csv",
                 H+"n3-native-vs-diagnostic-separation-20261123/Resolved_Separation_Runtime.py.txt",
                 H+"n3-assumptions-specification-calibration-separation-20261123/Sensitivity_Runtime.py",
                 H+"n3-household-tax-path-review-20261123/N3_Household_Tax_Reproduce.py",
                 H+"n3-pension-path-review-20261123/N3_Pension_Household_Government_Fund_Annual_Ledger.csv"):
        data = load(PIN,path)
        ck("support_fixed_bytes",(root/path).read_bytes()==data)
    load("8a8edb403b960cceb535f9b70461646e9374c229",H+"f-sq-n3-common-indicators-20261123/Annual_Comparison.csv")
    original,representative,fixed_macro,inherited = recover(root,work,load,read,ck,near)
    sq = {key(r):r for r in read(SQ,SQ_DIR+"Annual.csv")}
    f = {key(r):r for r in read(F,F_DIR+"Annual.csv")}
    sq_sense = {(r["variant"],*key(r)):r for r in read(SQ,SQ_DIR+"Sensitivity.csv")}
    f_sense = {(r["variant"],*key(r)):r for r in read(F,F_DIR+"Sensitivity.csv") if r["case"]=="F"}
    near("SQ_anchor",float(sq["C",2055,GG]["pb"]),-21.832,.00051)
    near("F_anchor",float(f["C",2055,GG]["pb"]),-58.902,.00051)
    weights = {tax:{sector:float(sq["A",2026,sector][tax])/float(sq["A",2026,GG][tax])
                    for sector in SCOPES[:3]} for tax in ("income_tax","corporate_tax","consumption_tax")}
    for w in weights.values():
        near("tax_weight_total",sum(w.values()),1.)
    authority = [dict(r,confirmed_lower_bound_trn=0,actual_available_trn=None,applied_in_main_trn=0)
                 for r in read(RED,RED_DIR+"Authority_Status.csv")]
    authority += [dict(resource_or_activity=scope,confirmed_lower_bound_trn=0,actual_available_trn=None,
                       applied_in_main_trn=0,reason="No verified appropriation, cash location or qualifying executor")
                  for scope in ("CENTRAL","LOCAL","SOCIAL_SECURITY","DEBT_ZERO_SURPLUS")]
    policy, raw_rows, mapping, authority_annual = {}, [], [], []
    for branch, records in (("N3",original),("R100_I",representative)):
        for (mode,y),(v,b,m,l,t,s,allocation) in records.items():
            fixed = fixed_macro[mode,y]
            if branch=="N3":
                for left,right in (("real_GDP_trn","real_gdp_trn"),("nominal_GDP_trn","nominal_gdp_trn")):
                    near("fixed_main_macro",v[left],float(fixed[right]))
                ck("main_GI_OFF",v["government_purchase_nominal_trn"]==v["public_investment_nominal_trn"]==0)
            vat = .10 if y<2032 else .12 if y<2034 else .15 if y<2038 else .18 if y<2040 else .20
            near("fixed_standard_vat_schedule",v["VAT_standard_rate"],vat)
            for k,rate in (("policy_labor_rate",.30),("policy_financial_rate",.20),("policy_estate_rate",.40)):
                near("fixed_model_target_tax_rates",v[k],rate)
            med, smed = t["medical"],s["medical"]
            near("medical_fixed_price_basis",l["medical_price_factor"],1)
            near("medical_native_cost_match",l["medical_G_cost_change_trn"],0)
            claimant = ("public_clinical_payment_delta_trn","insurer_clinical_payment_delta_trn")
            for w in (med,smed):
                near("patient_payer_identity",w["clinical_cost_delta_trn"],sum(w[k] for k in claimant)+w["patient_payment_delta_trn"])
                near("matched_partial_insurer_transfer",w["government_insurer_transfer_delta_trn"],w["insurer_transfer_receipt_delta_trn"])
            base_claims = smed["baseline_insurance_and_public_model_trn"]+sum(smed[k] for k in claimant)
            target_claims = med["baseline_insurance_and_public_model_trn"]+sum(med[k] for k in claimant)

            def program(w):
                return (w["medical_only_government_cost_delta_trn"]-w["public_clinical_payment_delta_trn"]
                        -w["government_insurer_transfer_delta_trn"]-w["medical_policy_interest_trn"]
                        +w["medical_other_spending_crowded_trn"])

            flows = dict(VAT=t["vat"]["direct_tax"]+l["VAT_increment_vs_fixed_trn"]-s["vat"]["direct_tax"],
                         LABOUR_BUSINESS_TAX=m["policy_labour_business_flat30_tax_delta_trn"],
                         FINANCIAL_TAX=m["policy_household_financial20_tax_delta_trn"],
                         DIVIDEND_TAX=.20*m["dividend"],
                         CORPORATE_TAX=m["policy_corporate_tax_delta_trn"],
                         REPORTED_ESTATE_TAX=m["policy_wealth_tax_delta_trn"]+l["estate_tax_change_trn"],
                         PUBLIC_PENSION=m["policy_pension_benefit_delta_trn"],
                         PENSION_DIVERSION=-v["pension_contribution_trn"],
                         PUBLIC_PAYROLL=m["policy_public_payroll_delta_trn"],IN_KIND=m["policy_in_kind_trn"],
                         MEDICAL_CLAIMS=target_claims/base_claims,MEDICAL_PROGRAM=program(med)-program(smed))
            # Attribution captures the final policy tax before the separately booked VAT and medical funding.
            near("direct_policy_tax_decomposition",sum(flows[k] for k in ("LABOUR_BUSINESS_TAX","FINANCIAL_TAX",
                 "DIVIDEND_TAX","CORPORATE_TAX","REPORTED_ESTATE_TAX")),v["policy_tax_delta_trn"],.000001)
            if allocation:
                ck("fixed_I_authority_zero",float(allocation["confirmed_authority_trn"])==0)
                near("fixed_I_G_off",v["government_purchase_nominal_trn"],0.)
                near("fixed_I_spend_reuse",v["public_investment_nominal_trn"],float(allocation["spending_I_nominal_trn"]))
                flows["HYPOTHETICAL_I"] = float(allocation["spending_I_nominal_trn"])
            if y==2026:
                for name in flows:
                    near("policy_initialization",flows[name],1. if name=="MEDICAL_CLAIMS" else 0.)
            policy[branch,mode,y] = flows
            ref = dict(branch=branch,condition=mode,year=y,reference_scope="N3_PARTIAL_CENTRAL_LOCAL",
                       tax_proxy_trn=v["total_tax_diagnostic_proxy_trn"],policy_tax_proxy_trn=v["policy_tax_delta_trn"],
                       N3_PB_candidate_trn=b["PB_trn"],N3_debt_candidate_trn=b["debt_end_trn"],
                       N3_cash_asset_candidate_trn=b["assets_end_trn"],N3_interest_candidate_trn=b["interest_trn"],
                       N3_medical_residual_trn=l["medical_unassigned_trn"],N3_rollover=b["rollover_share"],
                       VAT_standard=vat,VAT_food=.08 if y<2030 else vat,
                       lagged_VAT_base_trn=l["VAT_regular_taxexclusive_base_trn"],
                       lagged_wage_factor=m["lagged_wage_factor"],lagged_profit_factor=m["lagged_profit_factor"],
                       fixed_G_trn=v["government_purchase_nominal_trn"],fixed_I_trn=v["public_investment_nominal_trn"],
                       common_comparability="PARTIAL_BOUNDARY_NO_NETTING",
                       confirmed_authority_lower_trn=0,actual_available_trn=None)
            raw_rows.append(dict(ref,**{k:b[k] for k in FIN}))
            near("N3_partial_rollover_share",b["rollover_share"],.1)
            near("N3_refunding_equal_legs",b["assumed_gross_issue_trn"]-b["new_cash_borrowing_trn"],
                 b["assumed_gross_redemption_trn"]-b["cash_debt_redemption_trn"])
            near("N3_partial_debt_stock",b["debt_end_trn"],b["debt_begin_trn"]+b["new_cash_borrowing_trn"]
                 -b["cash_debt_redemption_trn"]+b["SFA_remaining_adjustment_trn"])
            near("N3_partial_asset_stock",b["assets_end_trn"],b["assets_begin_trn"]+b["asset_addition_trn"]-b["asset_draw_trn"])
            if y>2026:
                previous = records[mode,y-1][1]
                near("N3_partial_debt_carry",b["debt_begin_trn"],previous["debt_end_trn"])
                near("N3_partial_asset_carry",b["assets_begin_trn"],previous["assets_end_trn"])
            authority_annual.append(dict(branch=branch,condition=mode,year=y,scope="N3_CENTRAL_LOCAL_UNALLOCATED",
                                         confirmed_authority_lower_trn=0,actual_available_trn=None,
                                         cash_redemption_candidate=b["cash_debt_redemption_trn"],
                                         remaining_cash_asset_candidate=b["assets_end_trn"],
                                         booked_GI_trn=flows.get("HYPOTHETICAL_I",0.),
                                         use_status="HYPOTHETICAL_I_ONLY" if allocation else "G_I_OFF",
                                         released_hypothetical_trn=float(allocation["released_hypothetical_cash_trn"]) if allocation else 0.,
                                         unspent_hypothetical_trn=float(allocation["unallocated_retained_trn"]) if allocation else 0.))
            for name,(scope,kind,reason) in REFERENCE.items():
                value = m.get("policy_"+name,med.get(name))
                mapping.append(dict(branch=branch,condition=mode,year=y,flow=name,source="native partial record",
                                    scope=scope,category=kind,counterparty="UNASSIGNED",operation="NO_BOOKING",
                                    raw_policy_value=value,unit="JPY_TRILLION_NOMINAL",basis=reason,state="PARTIAL_REFERENCE"))
            for name,kind in FIN.items():
                mapping.append(dict(branch=branch,condition=mode,year=y,flow=name,source="N3 fixed partial fiscal",
                                    scope="CENTRAL_LOCAL_PARTIAL",category=kind,counterparty="UNASSIGNED",
                                    operation="NO_BOOKING",raw_policy_value=b[name],unit="JPY_TRILLION_NOMINAL",
                                    basis="Distinct financial boundary; no eligibility or additionality established",
                                    state="PARTIAL_REFERENCE"))
    c = next(x for x in raw_rows if (x["branch"],x["condition"],x["year"])==("N3","C",2055))
    for name,value in (("tax_proxy_trn",376.952),("N3_PB_candidate_trn",204.907),("N3_debt_candidate_trn",0),
                       ("N3_interest_candidate_trn",-38.191),("N3_cash_asset_candidate_trn",2152.669)):
        near("fixed_N3_2055_C_boundary",c[name],value,.00051)
    ck("fixed_N3_debt_zero_year",next(y for y in range(2026,2056) if original["C",y][1]["debt_end_trn"]==0)==2045)

    source = load(SQ,SQ_DIR+"Run.py").decode()
    source = hook(source,"def book(rt, values, sector, y):","def book(rt, values, sector, y, variant, mode):")
    start = source.index("    entries = rt.build_ledger(")
    end = source.index("    completeness =",start)
    source = source[:start]+"    entries, booked = apply_policy(rt, assembled, sector, y, variant, mode)\n"+source[end:]
    source = hook(source,'return row["primary_revenue"], row["primary_expense"], gross_capital, audit',
                         'return row["primary_revenue"], row["primary_expense"], booked["capital_formation"], audit, booked')
    source = hook(source,"income,expense,gross_cap,audit=book(rt,v,s,y)",
                         'income,expense,gross_cap,audit,booked=book(rt,v,s,y,variant,mode)\n'
                         '                    v.update(booked)\n'
                         '                    v["pension"]+=booked.get("pension_change",0.)')
    source = hook(source,"len(sensitivity)==1440","len(sensitivity)==(len(VARIANTS)-1)*360")
    context = {}

    def apply_policy(rt,amounts,scope,y,variant,mode):
        case = context["case"]
        branch = "R100_I" if case=="R100_I" else "N3"
        flows = {} if case=="CONTROL" else policy.get((branch,mode,y),{})
        entries, records = apply(rt,amounts,scope,y,flows,weights)
        if case in ("N3","R100_I") and variant=="CENTRAL_ESTIMATE":
            mapping.extend(dict(branch=branch,condition=mode,year=y,**r) for r in records)
        booked = {entry.category:entry.amount for entry in entries}
        booked["pension_change"] = flows.get("PUBLIC_PENSION",0.) if scope=="SOCIAL_SECURITY" else 0.
        return entries, booked

    ns = dict(__name__="fixed_sq_projection",apply_policy=apply_policy)
    exec(compile(source,SQ_DIR+"Run.py","exec"),ns)
    read_base = ns["read_macros"]

    def read_macros(inputs):
        baseline,diag = read_base(inputs)
        case = context["case"]
        if case=="SQ_POLICY":
            return baseline,diag
        dataset = representative if case=="R100_I" else original
        for k,(v,b,m,l,t,s,allocation) in dataset.items():
            previous = baseline[k]
            nominal,real,pop = v["nominal_GDP_trn"],v["real_GDP_trn"],t["demography"]["population"]
            if case!="R100_I":
                near("fixed_macro_population",pop,float(fixed_macro[k]["population"]),.01)
            price = (nominal/real)/(600/580)
            labor = t["labor"]
            if k[0]!="A" and case!="R100_I":
                near("fixed_macro_labor",labor,float(fixed_macro[k]["effective_labor"]))
                near("fixed_macro_deflator",price,float(fixed_macro[k]["deflator_index"])/100)
            baseline[k] = dict(previous,n=nominal,real=real,population=pop,prices=price,labor=labor,
                               wage=nominal/labor,household_resource=v["household_resource_DI_proxy_trn"],
                               consumption=v["consumption_real_trn"]*price,
                               medical=t["medical"]["baseline_insurance_and_public_model_trn"],
                               medical_unallocated=l["medical_unassigned_trn"],
                               **{g:previous[g]*pop/previous["population"] for g in ("age65","age75","agechild")})
        return baseline,diag

    ns["read_macros"] = read_macros
    variants = ns["VARIANTS"]
    ck("identical_SQ_F_four_sensitivity_keys",set(sq_sense)==set(f_sense))
    projected, table, runtime_checks = {}, {}, {}
    for case in ("CONTROL","SQ_POLICY","N3","R100_I"):
        context["case"] = case
        ns["VARIANTS"] = variants if case=="N3" else variants[:1]
        output = work/case
        output.mkdir()
        ns["run"](root,output)
        for name in ("Annual","Consolidation","Stock_Flow_Bridge","Fiscal_Residual","Sensitivity"):
            projected[case,name] = load_csv(output/(name+".csv"))
        table[case] = {key(r):r for r in projected[case,"Annual"]}
        v = json.loads((output/"Validation.json").read_text())
        runtime_checks[case] = v["checks"]
        dep = json.loads((output/"Dependencies.json").read_text())
        receipts.update({(r["commit"],r["path"]):r for r in dep["inputs"]})
    bridge, annual, sensitivity = [], [], []
    raw_index = {(r["branch"],r["condition"],r["year"]):r for r in raw_rows}
    for k,row in table["N3"].items():
        mode,y,scope = k
        control,policy_on_sq = table["CONTROL"][k],table["SQ_POLICY"][k]
        comparison = dict(row,n3_origin="COMMON_GFS_NON_ADOPTED")
        original_row = raw_index["N3",mode,y]
        if scope==GG:
            comparison.update(original_N3_tax_proxy=original_row["tax_proxy_trn"],
                              original_N3_partial_pb=original_row["N3_PB_candidate_trn"],
                              original_N3_partial_debt=original_row["N3_debt_candidate_trn"],
                              original_N3_partial_assets=original_row["N3_cash_asset_candidate_trn"],
                              original_N3_partial_interest=original_row["N3_interest_candidate_trn"])
        for metric in COMP:
            n,s,fv = (number(x.get(metric)) for x in (row,sq[k],f[k]))
            for case,value in (("SQ",s),("F",fv)):
                comparison[metric+"_"+case] = value
                comparison[metric+"_delta_vs_"+case] = None if n is None or value is None else n-value
        for metric in METRICS:
            s,c,p,n,fv = (accounting_metric(x,metric) for x in (sq[k],control,policy_on_sq,row,f[k]))
            if scope==GG and metric=="other_primary_expense":
                s = sum(accounting_metric(sq[mode,y,member],metric) for member in SCOPES[:3])
            econ,direct,interaction,total,with_n3 = (None,)*5
            if all(v is not None for v in (s,c,p,n)):
                econ,direct,with_n3 = c-s,p-s,n-c
                interaction,total = with_n3-direct,n-s
                near("bridge_identity",total,econ+direct+interaction)
            bridge.append(dict(condition=mode,year=y,scope=scope,metric=metric,SQ=s,F=fv,N3=n,
                               N3_path_only=c,SQ_path_with_fixed_N3=p,economic=econ,direct_on_SQ=direct,
                               interaction=interaction,direct_on_N3=with_n3,total_vs_SQ=total,
                               total_vs_F=None if n is None or fv is None else n-fv))
        if y==2026:
            for metric in COMP:
                if number(row.get(metric)) is not None:
                    near("same_2026_fiscal_initial",float(row[metric]),float(sq[k][metric]))
        if scope==GG:
            for metric in ("interest_paid","interest_received","cash_financing_need","actual_debt","actual_assets","actual_issuance"):
                ck("common_NA_preserved",number(row[metric]) is None)
        annual.append(comparison)
    sensitivity_metrics = ("pb","balance","net_interest","conditional_debt","conditional_net_issuance",
                           "conditional_uncovered_accrual_need")
    for row in projected["N3","Sensitivity"]:
        k, variant = key(row),row["variant"]
        sref,fref = sq_sense[variant,*k],f_sense[variant,*k]
        item = dict(row,source="COMMON_UNCHANGED_4")
        for metric in sensitivity_metrics:
            for label,ref in (("SQ",sref),("F",fref)):
                item[metric+"_"+label]=ref[metric]
                item[metric+"_delta_vs_"+label]=float(row[metric])-float(ref[metric])
        sensitivity.append(item)
    for k,row in table["R100_I"].items():
        if k[0]=="A":
            continue
        ref = raw_index["R100_I",*k[:2]]
        item = dict(row,variant="R100_I_FIXED",source="UNAUTHORIZED_EXISTING_BRANCH",
                    original_N3_partial_pb=ref["N3_PB_candidate_trn"] if k[2]==GG else None,
                    original_N3_partial_debt=ref["N3_debt_candidate_trn"] if k[2]==GG else None,
                    original_N3_partial_assets=ref["N3_cash_asset_candidate_trn"] if k[2]==GG else None,
                    booked_hypothetical_I=ref["fixed_I_trn"] if k[2] in ("CENTRAL",GG) else 0.)
        for metric in sensitivity_metrics:
            item[metric+"_delta_vs_central_estimate"] = float(row[metric])-float(table["N3"][k][metric])
            for label,rr in (("SQ",sq[k]),("F",f[k])):
                item[metric+"_"+label]=rr[metric]
                item[metric+"_delta_vs_"+label]=float(row[metric])-float(rr[metric])
        sensitivity.append(item)
    residual = []
    for row in projected["N3","Fiscal_Residual"]:
        mode,y,scope = key(row)
        r = raw_index["N3",mode,y]
        residual.append(dict(row,confirmed_authority_lower_trn=0,actual_available_trn=None,
                             N3_medical_partial_signed_trn=r["N3_medical_residual_trn"] if scope==GG else None,
                             N3_partial_SFA_trn=r["SFA_trn"] if scope==GG else None,
                             N3_partial_asset_candidate_trn=r["N3_cash_asset_candidate_trn"] if scope==GG else None))
    conn = [
        ("Unified income/corporate/VAT", "CONDITIONAL_ROUTING", "Fixed 2026 GFS tax shares; synthetic modeled differences added once; national tax-base overlap unresolved"),
        ("Public pension vs separate funds","PARTIAL_CONNECTION","Benefit and diverted existing public receipts connected; fund ownership, payments and returns outside the GFS ledger"),
        ("Medical payer claims","REPLACE","Covered GFS component multiplied by patient-excluded ratio; insurance programs and internal transfer routing unresolved"),
        ("N3 central/local fiscal candidates","PARTIAL_REFERENCE","Underlying partial SFA, transfer, cash, interest, assets and gross issuance remain separate from GFS"),
        ("Additional I","HYPOTHETICAL_ONLY","Fixed R100_I recorded as public capital acquisition; central allocation is a comparison convention"),
        ("Treasury and authority","UNRESOLVED","No actual cash bridge, bilateral holdings, government spending authority or qualifying redemption use established"),
    ]
    ck("all_financial_references_outside_PB",all(r["operation"]=="NO_BOOKING" for r in mapping if r["flow"] in FIN))
    ck("authority_lower_bound_and_unknown_actual",all(r["confirmed_authority_lower_trn"]==0 and
       r["actual_available_trn"] is None for r in authority_annual))
    ck("coverage",len(annual)==360 and len(sensitivity)==1680 and len(raw_rows)==150 and
       all(len(table[c])==360 for c in ("CONTROL","SQ_POLICY","N3","R100_I")))
    datasets = dict(Annual=annual,Key_Years=[r for r in annual if int(r["year"]) in KEY],
                    Fiscal_Bridge=bridge,Policy_Flow_Mapping=mapping,Control=projected["CONTROL","Annual"],
                    Consolidation=projected["N3","Consolidation"],Stock_Flow_Bridge=projected["N3","Stock_Flow_Bridge"],
                    Fiscal_Residual=residual,Authority_Status=authority,Authority_Annual=authority_annual,
                    Sensitivity=sensitivity,Original_Reference=raw_rows,
                    Connection_Status=[dict(item=a,state=b,reason=c) for a,b,c in conn])
    for name,rows in datasets.items():
        ns["write_csv"](out/(name+".csv"),rows)
    write_json(out/"Dependencies.json",dict(inputs=list(receipts.values()),fiscal_to_gdp_feedback=False,
               tax_scope_weights=weights,N3_dedicated_annex="NOT_IDENTIFIED"))
    total = sum(checks.values())+sum(sum(v.values()) for v in runtime_checks.values())+inherited
    write_json(out/"Validation.json",dict(status="PASS_DEFINED_CHANNELS",total=total,
               current_checks=dict(checks),reexecuted_common_runtime_checks=runtime_checks,
               reexecuted_upstream_worker_checks=inherited,main_case_years=90,control_case_years=90,
               interaction_reference_case_years=90,common_sensitivity_case_years=360,
               existing_I_fiscal_sensitivity_case_years=60,computed_case_years=690,
               reused_fixed_case_years=dict(N3_macro=90,SQ_fiscal=90,F_fiscal=90,I_macro=60),
               unresolved=["actual treasury financing","bilateral financial stock reconciliation",
                           "GFS insurer and fund ownership","observed unified tax base and split","full closure"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,required=True)
    parser.add_argument("--outdir",type=Path,required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        temp = Path(folder)
        root,out = args.root.resolve(),args.outdir.resolve()
        execute(root,out,temp/"first")
        second = temp/"reproduced"
        execute(root,second,temp/"second")
        files = sorted(p.name for p in second.iterdir())
        for name in files:
            if (out/name).read_bytes()!=(second/name).read_bytes():
                raise ValueError("Byte reproduction mismatch: "+name)
        receipt = out/"Validation.json"
        v = json.loads(receipt.read_text())
        v.update(byte_identical_reproduction=files,reproduction_checks=len(files),total=v["total"]+len(files))
        write_json(receipt,v)


if __name__=="__main__":
    main()
