"""Policy text <-> implementation map for supply-side channels (NON-CANONICAL). usage: python3 -I Policy_Map.py POLICY_DIR DEST
Every quoted text fragment is checked to occur verbatim in the named policy file at the fixed commit cd7034983 (Verification adds the result)."""
import csv, json, sys
from pathlib import Path
P, DEST = Path(sys.argv[1]), Path(sys.argv[2])
IMPL, PART, NONE, NIL = "IMPLEMENTED", "PARTIAL", "UNCONNECTED", "NO_TEXT_CLAIM_AND_NO_CODE"
rows = [
 # policy, file, quote, channel, status, code_location, evidence
 ("F","FreedomPolicies.md","教育国債新設、給付型奨学金復活","人的資本/教育支出(需要・施設・奨学金)",IMPL,"handoff/f-education-20261121/Model.py(_edu.step)→macro: invest_nom += education_facility_domestic_nominal_trn; desired += education_service_domestic_nominal_trn/coreD; cash += scholarship_grant_trn","純追加教育支出 2035年1.79→2055年2.66 trn。需要側と施設投資には入る"),
 ("F","FreedomPolicies.md","教育国債新設、給付型奨学金復活","教育ストックH→供給項",NONE,"Resolved_Common_Runtime: H=(1-education_decay)*H+education_nom/coreD。F統合版は education_program_budget=0,education_flow_share=0,scholarship_spend=0 に上書き(medical_education_integrated 取込時)","H=0(全年)、supply の教育項=0。教育支出はHに入らない"),
 ("F","FreedomPolicies.md","教育訓練費・人材開発投資に対する大幅税制優遇","人的資本→有効労働(訓練・就学の熟練蓄積)",PART,"f-education Model.py: skill_stock_worker_equivalents, education_effective_labor_added → t['effective_productive_workers'] += ... → labor → coreY=anchor*nonlabor*(labor/anchor)^0.65","2055年 有効労働+約17万人(労働の0.31%)→GDP約+0.2%。ラグ(school/scholarship/training_lag)あり。TFPではなく労働量換算"),
 ("F","FreedomPolicies.md","教育効果GDP+0.3%・賃金+0.2%","教育の水準効果(GDP・賃金)",NONE,"Resolved_Common_Runtime l.254,277: growth_hypothesis_mode=='EDUCATION_LEVEL' のとき education_level_effect=0.003, education_wage_level_effect=0.002 を使用。Fは 'STRUCTURAL_ONLY'","education_level=0(全年)。代替として上の労働経路が約+0.2%を出す(本文+0.3%と近い桁)"),
 ("F","FreedomPolicies.md","消費刺激+0.3-0.7%/年、投資促進+0.3-0.5%/年","成長率加算の仮説(消費・投資)",NONE,"Resolved_Common_Runtime l.257-259: growth_hypothesis_mode=='FINITE_FLOW_HYPOTHESIS' のとき finite=coreY*(consumption_hypothesis_pp+investment_hypothesis_pp)*phase。Fは STRUCTURAL_ONLY","finite=0(全年)。本文の数値は資源フロー(家計現金・投資フロー)へ読み替えられており、成長率加算としては未接続"),
 ("F","FreedomPolicies_Annex.md","設備投資・研究開発・人材投資","内部留保活用→設備・研究(資本)/人材",PART,"Resolved_Common_Runtime l.100-103: release=governance_eligible_retained*governance_release_fraction*phase; inv += release*(equipment+research); human=release*human(=0)","release=300×0.002=0.6 trn/年規模(段階導入)。設備・研究は投資→K→supplyへ。人材配分は0で未接続"),
 ("F","FreedomPolicies.md","大幅税制優遇","設備投資税制(特別償却)→企業投資",PART,"Resolved_Common_Runtime l.93-99: credit=scale*(.23*hyper_eligible_investment*hyper_extra_deduction+...); inv=firm_investment_response(0.3)*(credit-taxdelta)","投資→K(減価5%)→supply(収率0.10)。2055年 政策K 19.8, supply 1.85(GDPの0.34%)"),
 ("F","FreedomPolicies_Annex.md","デジタル","デジタル化/制度簡素化による生産性",NONE,"該当コードなし(nonlabor_factor は全施策共通の外生値: Resolved_Common_Runtime l.198)","生産性(TFP)経路は施策依存で存在しない"),
 ("F","FreedomPolicies_Annex.md","設備投資・人材投資・施設改善などに再投入","損税解消の再投入→資本/人材",NONE,"M20動的段のマクロ(Runtime.py/Resolved runtime)には損税の供給項への入力が見当たらない(損税は別モジュール・診断列)","供給項に入る経路を確認できない(診断列の範囲)"),
 ("N3","New3linesPolicies.md","企業優遇インセンティブ：配当性向60%以上かつ設備投資20%以上で法人税実効税率を16%まで引き下げ。","企業優遇→追加民間投資→K→supply",PART,"N3 corporate block(Components.py firm_*)→privI→K=(1-dep)K+I。BASE_REPLAY","2055年 政策K 8.1, supply 0.75, 追加民間投資+1.35 trn。企業手元資金 firm_uninvested −19.6(未投資が積み上がる)"),
 ("N3","New3linesPolicies.md","公務員正規雇用枠を拡大し","雇用アンカー(公務員正規化)→有効労働",NONE,"Components.py: r['n3_effective_labor_delta']=public_added_jobs*labor_effectiveness(0.8) は計算されるが、BASE_REPLAYの労働・coreYには接続しない","N3−SQ のコア差=0(全240行)。attribution報告も純増0(REGULARIZE)"),
 ("N3","New3linesPolicies.md","日本語N4以上必須","外国人材(GDP比5%以内)→労働",NONE,"BASE_REPLAYの労働・人口はSQと同一(GDP_core_difference=0)。chatgpt-n3-gdp-gap-causal-attribution 報告が『外国人GDP5%定義』を仕様未実装と記載","数量効果なし"),
 ("N3","New3linesPolicies.md","人口密度と生産性に基づきインフラ投資を優先順位付け","スマート・シュリンク→生産性/インフラ効率",NONE,"該当コードなし(attribution報告:『実都市投資と2039以降固有最適化効果』は未実装)","効果なし"),
 ("N3","New3linesPolicies.md","投資促進+0.3-0.5%/年","成長率加算の仮説(投資)",NONE,"Fと同様: growth_hypothesis_mode=='FINITE_FLOW_HYPOTHESIS' でのみ有効。N3の実行では finite=0(全年)","finite=0(全年)"),
 ("N3","New3linesPolicies.md","終末医療は緩和ケア主体へ移行","医療→健康労働(生産性)",NONE,"medical_health_labor_new_core_connection=False(Attribution runtime)","健康労働proxyは計算されるが固定コア/労働へ接続しない"),
 ("SQ","StatusQuo.md","教育国債の新設、給付型奨学金の抜本拡充のような大型施策は、財源確保の見通しが立たない限り実施しない","教育支出",NIL,"education_nom=0(SQ共通ベース)","本文と実装は整合(支出なし)"),
 ("SQ","StatusQuo.md","投資促進+0.3-0.5%/年","条件概要の『施策影響調整』(SQ側の記載)",NONE,"SQ共通ベースの政策資本 K=0, supply=0(全年)","本文の条件概要に記載があるが実装は政策資本ゼロ。SQでの意味は Owner 判断(F・N3 の同一文言と併せて確認)"),
 ("SQ","StatusQuo.md","明示的な制度改革パッケージ","制度改革→生産性",NIL,"該当コードなし","本文は『制度改革パッケージではない』と記述。実装と整合"),
 ("COMMON","FreedomPolicies.md","実質GDP年1%、インフレ年2%、名目GDP年3%。","基調成長(非労働)",IMPL,"nonlabor_factor*=1+base_growth-risk(l.198)/ Runtime.adapt","3者共通の外生値。今回の感度で経路を変更可能と確認"),
]
out, checks = [], []
for pol, fn, q, ch, st, code, ev in rows:
    txt = (P/fn).read_text(encoding="utf-8"); found = q in txt
    ln = next((i+1 for i, l in enumerate(txt.splitlines()) if q in l), None)
    out.append(dict(policy=pol, policy_file=f"policies/{fn}", line=ln, quote=q, channel=ch, status=st, code_location=code, evidence=ev, quote_found_verbatim=found))
    checks.append(dict(check=f"quote found: {pol} {q[:24]}", ok=found, detail=f"line {ln}"))
DEST.mkdir(parents=True, exist_ok=True)
with open(DEST/"Policy_Text_Implementation_Map.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
json.dump(checks, open(DEST/"Policy_Map_Quote_Checks.json", "w"), indent=1, ensure_ascii=False)
print(sum(c["ok"] for c in checks), "/", len(checks), "quotes found")
for c in checks:
    if not c["ok"]: print("MISSING", c)
