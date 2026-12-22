# Interface（次Workネイティブ接続仕様）  ※全関数は既定OFF・純関数・未同定はNone
モジュール `Code/intl.py`（＋`expect.InfoSet`、`plan.py`、`fundalloc.Ledger`）。

## 置換点
| 置換点 | 現行（最新Work） | 接続関数 | OFF回帰 |
|---|---|---|---|
| ROW輸出向け現金の配分 | `NativeROW.clear_rows`: 旧債先・残余を当年へ比例 | `waterfall(X, old, current, "WORK_E1")` | 120行で記録値と差2.8e-14。ONでも同モードは同値 |
| 輸出債権の台帳 | 旧債一覧＋実受取人 | `ClaimBook`（purchase/recover） | 買取なしなら現行と同じ。回収は現行保有者へ年1回 |
| 未収ロール | close=open+new−旧債回収 | `stock_roll` | 120行で残差2.3e-13 |
| BOP補填 | 0 | `bop_guard` | 正値は拒否 |
| 通貨別残高・外貨交換 | なし（円評価集計） | `FXBook`, `fx_exchange`, `revaluation` | 経路なしなら無変更。評価差は非現金 |
| 相殺 | 実行0（上限のみ） | `setoff`（同一相手・通貨・合意・契約が全てTrueのときのみ） | 識別なしで実行0 |
| 貿易金融 | なし | `bank_advance`（預金＝貸出、容量=自由流動性/コスト） | 経路なしなら0 |
| 保有者按分 | なし | `holder_split_recovery`, `purchase_step` | 買い手なしで現行と同じ |

## 時点別入出力
OPENING（期首未収・預金・自由流動性）→EXPECT→SCREEN（開始時上限のみ）→DELIVERY→SETTLE（ROW現金X、旧債回収、買取、相殺、貿易金融の実行）→CLOSE。`expect.InfoSet`で当年の決済結果を事前審査に先読みさせない。

## 既存台帳との対応
旧債の原債権者と現行保有者を別に持つ（Work `old_destinations`）。買取は帰属変更を一度、現金支払を一度。回収は現行保有者のみ。既存預金に反映済みの旧債回収を再加算しない（`stock_roll`で回収を一度だけ差引く）。

## 限定ON条件・事前判定基準
(1) ネイティブOFF回帰が現行出力とバイト一致 (2) 試験（141＋117＋106）全通過 (3) 現金・債権債務・通貨別・BOPの保存、BOP自動補填0、二重使用拒否 (4) 候補ごとに `Results/Unidentified.csv` の解消条件が満たされる。満たされない候補（相殺、買取、貿易金融、外貨交換）は内生ONにしない。人工シナリオ（`Purchase_Scenario.csv`等）は実装試験用で、政策効果の根拠にしない。

## 次Workでの利用
(a) 現行規則のまま同モードで接続しOFF回帰を確認 (b) 買い手資金源・価格の根拠が得られた場合のみ買取を限定ON (c) 銀行流動性容量は既存パラメータを使用（再校正しない）。
