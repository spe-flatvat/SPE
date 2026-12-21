# Work接続仕様（共通企業投資・価格・政府余剰資金）
全関数は `Code/invest_surplus.py`。既定は現行動作（NATIVE換算、余剰未記帳=OFF）。SQ/F/N3共通の入力・状態・試行確定破棄契約。
## A. 投資意思決定と名目実質変換
置換点：native年次処理で `invest = nominal_formation / d` を実行している箇所（AgentYear.patch が示す diagnostic.formation の呼出し位置）。
- `price_for_capital(p_gdp, p_investment=None)`：投資財価格が同定されていれば IDENTIFIED、無ければGDPデフレータを PROXY として状態付きで返す（隠さない）。
- `real_formation(budget, price, mode, real_authorized, base_price)`：NATIVE（既定、現行）／CAPPED（決定が承認した実質量で上限、未使用の名目額は企業に残り現金は創出しない）／BASE_PRICE（診断専用、CF1の規約）。
- `convert_nominal_to_real(amount, price, unit)`：単位がREALの金額の再換算（二重実質化）を拒否。
- `investment_split(formation, depreciation)`：更新充足／拡張／更新不足を分離。`capital_update`：K=K_open+F−dep（負は拒否）。
- 年内順序：需要見通し・資金制約→名目予算→（価格・承認量）→real_formation→納品・現金支払→capital_update→翌年容量（容量=A×K_open^0.35、固定出力で全行一致）。
状態：資本ストック、価格状態（IDENTIFIED/PROXY）、未使用予算。回帰：OFF＝既存SQ_OFF一致、S1〜S5不変、NATIVEで形成=I/P（Checks C01）、K恒等式（C02）。
## B. 政府余剰資金
置換点：Work財政台帳の `surplus_unallocated`（現状は地方スコープの年次フローと累積メモのみ、資産勘定なし）。
- `SurplusFund`（スコープ別の残高、試行→`accrue(kind='SURPLUS')`／`use(scope, amount, authorisation)`→確定は年1回、破棄可）。未カバー需要は資産として受入れない。承認なしの使用・償還・スコープ間移転は拒否。`surplus_journal(scope, amount)` は `scope.deposit` DR／`scope.surplus_reserve` CR。
- `debt_identity_residual`：dDebt=−PB+純利払い−取崩し+取得−未カバー+余剰、スコープ別に全行で閉じる（C11）。
- 年内順序：税収・歳出→PB→（中央のみ）発行・未カバー→地方余剰の記帳→翌年繰越。CF4（配分）は保留で、配分規則を持たない。
回帰：記帳OFFで既存結果不変、記帳ONの繰越残高は Work の累積メモと一致（C12）。
## 限定ネイティブ実行条件（次回Work、今回は未実施）
(1) 投資財価格指数を出力（IDENTIFIED化）し、CF1とBOTHの間の中間値で2系列のみ実行。(2) CAPPED用の承認量（投資決定表）を27系列相当の実行から出力。(3) 地方余剰の保有形態（預金等）と GOV部門預金（+265.9との差231.1）の照合列を出力。(4) 配分は別承認。
