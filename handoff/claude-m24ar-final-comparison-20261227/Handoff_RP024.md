# RP-024への引継ぎ（M24ar）

RP-024は PENDING のまま。本納品はRP-024の文書を更新していない。

## 使うファイル

| 用途 | ファイル |
|---|---|
| 数値（定義・単位・状態つき） | `Data/RP024_Values.csv`、`Data/RP024_Definitions.csv` |
| 年次（2027〜2055年） | `Data/Public_Candidate_Annual.csv`、基準年は `Data/Base_Year_2026.csv` |
| 施策条文と接続状況 | `Data/Policy_Correspondence.csv` |
| 公開条件・制約 | `Data/Public_Conditions_Limits.csv` |
| 閲覧画面 | `UI/Comparison_M24ar.html` |

## 文書へ反映する前に決めること

1. −0.5%成長のN3で企業投資が止まり実質GDPが急落する結果を、どう扱うか（`Report.md` 第3節）。
2. 反復回数の指標（C13／年ごとの実反復）。
3. N3の医療負担は「窓口50%の上限側の近似」と書く。「実効負担率50%が確定」とは書かない。55%は算出基準で、未接続と書く。
4. `GM_PZ_PS4_N3` は値がない（STOP）。

## 書いてはいけないこと

- 候補値を正式値、検算済み、採用済みとして書くこと。
- F 50:50の予定額を、実払いした額として書くこと。
- 損税相当額の事後推計を、モデル内の効果として書くこと。
