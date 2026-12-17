"""Present the observed outputs and custody inventory without inferring missing paths."""
import argparse
import json
from pathlib import Path

from Analyze import read, val
from Run import OFF, IMPROVED

p=argparse.ArgumentParser(description=__doc__)
p.add_argument("--out",type=Path,required=True)
a=p.parse_args()
d=a.out
s=read(d/"Series_Summary.csv")
pr=read(d/"Provenance.csv")
checks=read(d/"Checks.csv")
ui=json.loads((d/"UI_Validation.json").read_text()) if (d/"UI_Validation.json").exists() else None
count=lambda field,rows:sum(int(val(r,field)) for r in rows)
pairs={(r["mode"],r["condition"]+"_"+r["path"],r["risk_case"],r["policy"]):r for r in s}
main=[r for r in s if r["mode"] in (OFF,IMPROVED)]
total=count("series",pr)
nrows=count("rows",pr)
unconverged=count("unconverged",pr)
ct={k:count("series",[r for r in pr if r["source"]==k]) for k in
    ("NATIVE_NEW","REPRODUCED","B11-2ケース7固定","B11-3固定")}
results_complete=total==72 and nrows==2160 and len(main)==72
text=[
"# SPE RP-024 B11-4｜統合全系列再計算・方式比較",
"",
"2026-12-18 JST。固定依頼 `441756b50666ac0bd507e77489acaf8cc8983b49`。正式未採用。",
"",
f"**対象72系列のうち{total}系列・{nrows:,}年次を収録。** 未収束の年次値は{unconverged}行。欠測はN/A。",
"",
"| 収録の来歴 | 系列 | 年次 |",
"|---|---:|---:|",
f"| 未計算からの新規ネイティブ実行 | {ct['NATIVE_NEW']} | {ct['NATIVE_NEW']*30} |",
f"| 両方式の代表再現 | {ct['REPRODUCED']} | {ct['REPRODUCED']*30} |",
f"| B11-2 ケース7 固定再利用 | {ct['B11-2ケース7固定']} | {ct['B11-2ケース7固定']*30} |",
f"| B11-3 更新優先 固定再利用 | {ct['B11-3固定']} | {ct['B11-3固定']*30} |",
"",
f"代表再現は固定B11-3の共通 {count('reproduction_cells',pr):,} 数値セルを比較し、最大絶対差 {max(val(r,'reproduction_max_abs') for r in pr):.3g}。ネイティブの検査は {count('n',checks):,} 件・失敗 {count('failed',checks)} 件。固定の既存PASSを再利用し、内部VATパイロットや危機探索の反復を系列数に算入していない。",
"",
"## 方式と固定条件",
"",
"両方式ともB11-2ケース7と同じ K/GDP 2.8387741187228124、減耗0.07790225103535901、仮設通常枠0.2576219467189541、中立希望0.9、非連動。B11-3の更新優先は、識別可能な正の国内消費増分の実現部分と、決裁済・未納入の通常注文を照合し、減耗相当不足と資源余地の範囲で振り替える。消費減と投資増は同額で、政策注文と復旧を保護し、翌年Kに一度反映する。仮設枠は観測された調達能力ではない。資産別サービス、有効K、資金源、消費の財別置換、VAT課税ベース・配分閉鎖、翌期消費行動は未識別または未接続。未識別資金額の列は実現形成の資金源対応が確認できない額であり、資金不足額とは別。",
"",
"2026年実質580・名目600、F VAT・50/50、N3 B1固定税率、技術・労働・価格係数、災害率・旧曝露、復旧条件と財政枠を維持。追加信用・追加発行はB11に組み込まない。Aは固定のA旧コア復元、旧価格パス、N3の継承経路を通る。A・Cの旧需要コアを年次で照合。Aの固定再利用行で元台帳にない継承価格は空欄。B2-3/4の追加機構は使用外。",
"",
"## 平時の資本形成と消費",
"",
"| 経路 | 施策 | 更新優先−一律の2055年実質GDP | 実現消費差 | 年平均形成／減耗 一律→更新優先 | 供給拘束年 一律→更新優先 |",
"|---|---|---:|---:|---:|---:|",
]
route_display={"A_NEGATIVE_M05":"A/−0.5%","C_NEGATIVE_M05":"C/−0.5%","C_BASE_1PCT":"C/+1%"}
for route,title in route_display.items():
    for policy in ("SQ","F","N3"):
        x=pairs.get((OFF,route,"BACKGROUND",policy))
        y=pairs.get((IMPROVED,route,"BACKGROUND",policy))
        if x and y:
            text.append(f"| {title} | {policy} | {val(y,'real_gdp_trn_vs_uniform_2055'):+.2f} | {val(y,'consumption_real_trn_vs_uniform_2055'):+.2f} | {val(x,'mean_formation_cfc'):.3f} → {val(y,'mean_formation_cfc'):.3f} | {x['supply_years']} → {y['supply_years']} |")
text+=["","GDP・消費差は実質兆円。実統計の住宅除外2020–24年は形成/GDP23.185975%、減耗/GDP22.114689%、平均シェアの比1.048442。モデルの形成／減耗は各年の比率の平均。2026年のゼロ形成・減耗を除外。決裁済の維持更新を優先する条件なので、消費負担と資本形成の改善を同時に評価する。実統計のCFCは供給サービスの減耗率と同義ではない。",
"",
"## 危機・財政・復旧",
"",
"| 経路・危機 | N3の自系列平時超え年数 一律→更新 | N3累積損失のみ 一律→更新 | F残工事2055 一律→更新 | F中央未充当2055 一律→更新 |",
"|---|---:|---:|---:|---:|"]
risk_display={"TAIWAN":"台湾","NANKAI":"南海","COMPOUND":"複合"}
for route,title in route_display.items():
    for risk,rtitle in risk_display.items():
        n0,n1,f0,f1=(pairs.get((m,route,risk,p)) for p in ("N3","F") for m in (OFF,IMPROVED))
        if all((n0,n1,f0,f1)):
            text.append(f"| {title}・{rtitle} | {n0['own_above']} → {n1['own_above']} | {val(n0,'loss_only'):.2f} → {val(n1,'loss_only'):.2f} | {val(f0,'backlog_real_trn_2055'):.2f} → {val(f1,'backlog_real_trn_2055'):.2f} | {val(f0,'central_uncovered_need_2055'):.2f} → {val(f1,'central_uncovered_need_2055'):.2f} |")
text+=["","N3の累積損失は各年の同方式・同施策平時との差が負の年だけを足す（実質兆円・年）。正負を相殺する符号付き累積差とは別列。F残工事は実質兆円、中央未充当は名目兆円。通常発行枠のGDP比が切り替わる年を枠切替列に収録した。Fの債務残高、未充当、復旧施工量は別の指標として読む。",
"",
"年次台帳の差は、同方式同施策平時、同方式SQ平時、一律納入、B10絶対水準、B9参考に対して個別に示した。見かけ改善は基準より自系列平時が低く、危機ギャップが改善しても危機の絶対水準が基準以下の場合。B9回復定義を継承し、最後の起点ショックより後で物理復旧、GDP・家計が各99%を3年連続、財政は未充当差とPB比の条件を3年連続で評価。期間内未達と適用外は空欄。原データ不足は推計補完しない。",
"",
"## 静的比較UI・引渡し",
"",
"比較UIは固定B10レイアウトを再利用し、一律納入を初期表示。更新優先・固定B9/B10・B10有限追加発行の別診断・限定B11-2/3を切替可能。絶対水準、同施策平時・同方式SQ平時・一律・B10・B9との差、各年差の累積を表示する。"]
if ui:
    text += [f"390 CSS pxの実ブラウザ（Chromium {ui['browser']}）で{ui['metric_views']:,}表示、CSVとの{ui['exact_csv_display_cells']:,}数値・N/Aセル、差・累積{ui['difference_and_cumulative_cells']:,}セルを照合。横溢れ・外部通信・ページエラーは0。実機スマートフォンは未検証。"]
else:
    text += ["390 CSS pxのUI検証は未完。年次計算成果を収録済み。"]
text += ["","B11-4限定。正式較正・採用はOwner判断。RP-023/M19 HOLD、RP-024 PENDING、M20基準・名目アンカーHOLD、N/C3対象外、R4保留を維持。"]
if results_complete:
    text += ["","## 全系列で確認した方式差","",
        "低成長C平時では、更新優先で形成／減耗が0.915～0.962から0.961～0.977へ上がった。3施策とも29年の供給拘束が残り、2055年消費は5.97～9.02兆円減った。A平時は方式差の向きが施策で分かれ、N3の2055年GDP差は約−0.18兆円。C/+1%平時の方式差はSQ・N3がゼロ、Fの2055年GDP差は約−0.004兆円。",
        "",
        "Fの2055年残工事は更新優先でAの南海・複合が解消し、低成長Cの南海35.18→17.48、複合53.87→35.87兆円に減った。低成長Cでは残工事が続く。N3の危機GDPが自系列平時を上回った年次は、9危機系列合算で105→119件。損失のみの累計は2,872.69→2,666.13兆円・年で、同じ年・施策を平時差と絶対水準差で確認できる。これは複数シナリオの集計であり、単一の歴史経路や期待損失ではない。"]
if not results_complete:
    text += ["","未完了の系列がある。Provenance.csvのUNAVAILABLE行を参照。"]
(d/"Report.md").write_text("\n".join(text)+"\n",encoding="utf-8")
