# 統計・制度・仮定の区分

| 区分 | 内容 | 出所 |
|---|---|---|
| 制度 | 準備預金は対象金融機関の対象債務に法定準備率を適用。日銀当座預金は金融機関相互、政府・日銀との決済にも用いる。 | [日本銀行 準備預金制度](https://www.boj.or.jp/about/education/oshiete/seisaku/b33.htm)、[日銀当座預金の統計FAQ](https://www.boj.or.jp/statistics/outline/exp/faqbase.htm) |
| 決定時点 | 2026年12月18日に無担保コール翌日物の誘導目標を1.5%程度と決定。付利1.5%、基準貸付1.75%は12月21日適用。所要準備額相当部分は付利対象外。直前の誘導目標・付利・基準貸付は1.25%、1.25%、1.50%。 | [2026年12月18日決定](https://www.boj.or.jp/mopo/mpmdeci/mpr_2026/k261218a.pdf)、[2026年9月18日決定を収録した報告書](https://www.boj.or.jp/mopo/diet/d_report_2026/semi2612a.pdf)、[10月決定](https://www.boj.or.jp/about/organization/policyboard/pb_geppo/data/pbgp2610a.pdf) |
| 制度 | 補完貸付は日銀が承認した取引先による申請、差入れ担保、原則翌営業日返済、基準貸付利率を条件とする。 | [補完貸付制度](https://www.boj.or.jp/mopo/measures/mkt_ope/len_a/index.htm)、[基本要領](https://www.boj.or.jp/mopo/measures/term_cond/yoryo20.htm) |
| 制度 | 共通担保オペの貸付期間は都度決定し10年以内。入札での決定、都度の固定利率、または補完当座預金適用利率に連動する方式。貸付額・先と約定は個別確定。 | [基本要領](https://www.boj.or.jp/mopo/measures/term_cond/yoryo33.htm)、[2026年9月25日現在の取引概要](https://www.boj.or.jp/mopo/measures/mkt_ope/ope_a/opetori12.htm) |
| 制度 | 適格担保の価格は券種・残存期間別の掛目を時価等に乗じる。国債残高の総額だけでは対象銘柄・時価・掛目・既拘束額を確定できない。 | [日本銀行 適格担保](https://www.boj.or.jp/mopo/measures/mkt_ope/eli_a/)、[適格担保の担保価格 2026年10月9日改正](https://www.boj.or.jp/mopo/measures/mkt_ope/operule01.htm) |
| 観測入力 | BOJ 2026Q1部門別集計を期首代理値に使用。別時点のFoF 2025年末では日銀貸出約80.0兆円・日銀預け金約470.9兆円。貸出相手先別の担保・利用条件は含まない。 | [日本銀行 資金循環統計](https://www.boj.or.jp/statistics/sj/index.htm)、固定Claudeの Statistics_Comparison.csv、既存 BOJ_Heterogeneity_2026Q1.csv |
| 診断仮定 | 既存漏出5%。流動性最低係数は期首の代理準備対顧客預金比の半分。法定準備率や経済全体の観測比と同一視しない。M3の比率点と金利ショックは固定経路での感度。 | 固定Work NativeCredit.py、fin_credit.py、Data/Configuration.json |

確認対象日は2026年12月20日。観測点を2027–2055年の政策・付利経路へ延長しない。貸付先の個別指定、適格銘柄・掛目・先約定、施設実行枠、既拘束の実データはモデルで未同定。M2の調達・担保拘束・返済・利払いは全期間ゼロ。

2026年10月改正表の通常国債・国庫短期証券の掛目は、残存期間が短い区分から99%、99%、98%、97%、94%、93%。変動利付・物価連動等は同じ行の適用範囲外。日銀向けの差入れを事実として記帳するには、実際の銘柄、当日の価格、他取引への拘束と個別約定が必要。
