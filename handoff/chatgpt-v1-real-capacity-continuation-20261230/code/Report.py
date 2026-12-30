"""Build the research report from the annual decomposition and run checks."""
from pathlib import Path
import sys
import pandas as pd

root=Path(sys.argv[1])
d=pd.read_csv(root/"Capacity_Decomposition.csv").set_index(["case","year"])
a=pd.read_csv(root/"Annual.csv").set_index(["case","year"])

def fmt(v):
    return f"{v:,.2f}" if pd.notna(v) else "—"

def row(items):
    return "| "+" | ".join(str(i) for i in items)+" |"

def table(header):
    return [row(header),row(["---"]*len(header))]

out=[
    "# SPE 実体経済縮小の原因分解と金融循環の追試",
    "",
    "固定依頼 15ad4555f1b2c37b63f2d5d1d9c118ebab9d97f7。対照 9a01b68999bcad9a0da7094c6552f47bdbe030d5。"
    "研究条件は非労働成長−0.5%、複合リスク、対日支払50%、R100。",
    "",
    "## 何が生産能力を下げたか",
    "",
    "能力は580に、技術指数、非資本操業ショック、有効労働指数の0.65乗、"
    "当年毀損控除後の期首資本指数の0.35乗を掛けて求める。基準年の期首資本は2,123.10、"
    "減耗率は年7.3479%。Growth.pyの式とAgentYear.pyの取引後資本繰越を別々に確認した。"
    "−0.5%は技術指数のみを毎年更新する。資本形成をもう一度直接差し引く項は存在しない。",
    "",
    "人口、15–64歳人口比、15–64歳人口当たりのモデル就業量、技能係数の積として有効労働を分解した。"
    "就業量には高齢者と国籍構成の効果が含まれる。労働時間は固定人口入力でNOT_CONNECTEDとされ、独立の寄与は識別できない。"
    "2056年以降は既存シナリオの2045–2055年傾向延長。技術指数は政策共通のシナリオ前提で、観測TFPの予測とは区別する。",
    "",
    "基準年差と前年差を対数平均ディヴィジア法で加法分解した。乗法交互作用は対数平均で配分し、"
    "再構成と資本繰越の残差をCapacity_Checks.csvに収録した。単位はモデルの実質兆円。",
    "",
    *table(["ケース","年","能力","人口","年齢構成","就業等","技能","技術","操業","期首資本","当年毀損","稼働率"]),
]
terms=("capacity","base_population","base_working_age_share","base_workers_to_working_age",
       "base_endogenous_skill","base_technology","base_disruption","base_opening_capital",
       "base_current_damage","utilization")
for case in ("JOIN_SQ","JOIN_F","JOIN_N3","LIQ_N3","RC50_SQ","RC50_F","RC50_N3","RCTIMING_N3"):
    for year in (2055,2075):
        if (case,year) in d.index:
            out.append(row([case,year,*(fmt(d.loc[(case,year),k]) for k in terms)]))
out += ["", "### 2055年度から2075年度までの能力低下", "",
        *table(["ケース","能力差","労働の合計","技術","期首資本","操業と当年毀損","残差"])]
for case in ("JOIN_SQ","JOIN_F","JOIN_N3","LIQ_N3","RC50_SQ","RC50_F","RC50_N3","RCTIMING_N3"):
    if (case,2075) not in d.index: continue
    late=d.loc[(case,2075)]
    labor=sum(late["late_"+k] for k in ("population","working_age_share","workers_to_working_age","endogenous_skill"))
    out.append(row([case,fmt(late.capacity-d.loc[(case,2055),"capacity"]),fmt(labor),
                    fmt(late.late_technology),fmt(late.late_opening_capital),
                    fmt(late.late_disruption+late.late_current_damage),fmt(late.late_residual)]))
out += [
    "",
    "前回N3の2075年度は、人口と就業構成の合計−106.21、技術指数−105.50、期首資本−60.65。"
    "稼働率は1、希望需要は能力を上回った。端点の低下は主として供給側で、"
    "急落のない年にも技術指数と有効労働が低下する。",
    "",
    "前回のN3で、外貨契約を含むJOINから資金化制約だけのLIQを引くと、2075年度能力は−24.02。"
    "有効労働・技術・当年毀損が同じで、期首資本の差は−339.86。2074年度までの累積形成差−456.04と"
    "累積減耗差−116.17で閉じた。これは外貨契約条件の差から実現した金融・投資経路の影響であり、"
    "−0.5%の技術前提による縮小と切り分けられる。LIQにも共通金融制約が残るため、−24.02は人工的縮小全体の推定値ではない。",
    "",
    "## 今回の実装",
    "",
    "受理台帳に有効労働、技術、操業倍率を追加。実現投資を期末資本へ計上し翌期供給能力へ渡す既存の恒等式を照合した。"
    "資本の二重控除は確認されず、人口・技術の前提を改変する補正は導入していない。",
    "",
    "対外資産のCASH_BIDSはGDP比由来の注文枠を、家計の先行注文と預金余力、企業・金融の預金余力の2%に置換する。"
    "2%は研究上の注文性向。買い付け実行には各主体の手元資金と適格輸出債権が必要で、購入を強制しない。",
    "",
    "支払済み輸入を対象として、銀行の保有外貨債権の譲渡上限と海外部門の拘束控除後円資金を両方適用した。"
    "この処理は銀行外貨債権の減少、海外部門外貨現金の増加と円預金減少を伴う。"
    "同年度還流感度では輸出換金前に既存保有債権だけを売却可能とし、新規発行を同年の還流原資にしない。"
    "輸入分配の75%は上限の感度値。既存契約の利率1%と満期15年を維持した。",
    "",
    "## 実計算と検証",
    "",
]
try:
    checks=pd.read_csv(root/"Checks.csv")
except pd.errors.EmptyDataError:
    checks=pd.DataFrame()
if checks.empty:
    out += ["本納品の時点で追加実計算は進行中。上の原因分解は前回完走原本からの実測台帳照合に基づく。"]
else:
    out += table(["ケース","受理最終年","最大受理残差","会計","収束","年度範囲"])
    for _,r in checks.iterrows():
        out.append(row([r["case"],r.last_year,f"{r.accepted_residual_max:.3g}",r.accounting_pass,r.solver_pass,r.coverage_pass]))
    period=pd.read_csv(root/"Period_Check.csv")
    out += ["",f"30年と50年の共通期間は {period.common_values_exact.sum()}/{len(period)} 表で共通の値が完全一致。"
                "生CSV本体の格納は後続工程。"]
    cols=("real_gdp","real_firm_formation","export_claim_close","row_fx_cash_close","row_fx_import_received",
          "nfc_loan_arrears","nfc_credit_approval","nfc_credit_execution")
    out+=["",*table(["ケース","年","実質GDP","実質企業投資","輸出未収","外貨現金","輸入経由還流","企業延滞","承認","実行"])]
    for name in ("JOIN","RC30","RC50","RCTIMING"):
        for policy in ("SQ","F","N3"):
            for year in ((2055,) if name=="RC30" else (2055,2075)):
                tag=(name+"_"+policy,year)
                if tag in a.index: out.append(row([*tag,*(fmt(a.loc[tag,k]) for k in cols)]))
    out+=["",*table(["ケース","輸入経由還流の累計","停止年度","再開年度"])]
    for case in checks.case:
        f=a.loc[case]
        out.append(row([case,fmt(f.row_fx_import_received.sum(min_count=1)),
                        " ".join(map(str,f.index[f.credit_stopped])) or "—",
                        " ".join(map(str,f.index[f.credit_restarted])) or "—"]))
out += [
    "",
    "## 残存範囲",
    "",
    "企業増資・債務株式化・退出時設備毀損の新規取引は未実装。既存の配当制限、銀行増資、借換え、延滞償却を使用。"
    "N3の信用制約を信用需要、承認・実行、営業収支、元本返済、実現投資に接続した。"
    "国債の市場清算利回り、非居住者注文、銀行の資産負債金利感応度、償還不能処理は未実装。"
    "先行研究で資金化率50%の単独効果が小さかった結果を維持する。新規成果は研究版。",
    "",
    "既存生CSV1,300点は実行原本と索引を維持。追加原本はRaw_Index.csvに実行ルート、パス、サイズ、SHA-256を記録。"
    "GitHubへの生CSV全量格納は後続工程。",
    "",
]
(root/"Report.md").write_text("\n".join(out))
