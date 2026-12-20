# Interface（次回Workの接続仕様：最小実装）

## 1. 実ファイル・関数
- `Code/fulfilment.py`：`allocate_supply`、`gdp_from_deliveries`、`tax_by_source`、`flow_class`、`is_taxable_flow`、`capital_close`、`journal`、`Session`、`wedge_views`。
- `Code/trade_credit.py`（前回納品と同一バイト）：`settle_order`、`collect_old_debt`、`roll_credit`、`RecognitionLedger`。
- Work側の置換対象：`NativeTrade.settle`（`settle_order(order,paid,order,terms)` の供給引数）、AgentYear の `expenditure -= losses["domestic_orders"]`、`invest -= losses["capital_orders"]/d`、`consumption_target -= losses["household_orders"]`。

## 2. 置換点と入出力
1. **供給配分：** `NativeTrade.settle` の第3引数（供給余力）に、当年の供給可能量（能力×デフレーター）から先行注文の納入量を引いた残余を渡す。または年内に `allocate_supply(orders, 能力名目)` を呼び、既存の優先順位（リスト順）を保つ。
2. **楔の二分：** `losses` を `wedge_views` で「識別済み未履行」と「未同定繰延」に分け、GDP・資本形成・消費税基礎へ差し引くのは識別済みのみ（旧式楔との並記を診断として残す）。
3. **税源：** 履行依存の課税基礎（製品価値・利潤）と独立の基礎（移転・賃金系の一部）を `tax_by_source` で分け、全税源の発生と現金を別列に保存。未履行を全税源から一律控除しない。
4. **旧債回収：** `collect_old_debt` のGDP・所得寄与0を維持。課税対象外（`is_taxable_flow`）。
5. **記帳：** `journal` の対向記帳（納品・現金・信用のみ。未履行は記帳しない）。請求書IDは `RecognitionLedger` で一度だけ。

## 3. 年内順序
旧債期日分の収納 → 現金履行 → 取引信用履行（枠・同意・リスク）→ 供給配分（優先順位維持、裏付けのない注文は未履行、条件未同定は別掲）→ GDP（納入量から。能力へ強制一致しない）→ 所得・税源別発生と現金 → 資本形成 → 預金・信用残高ロール。

## 4. 保存則
注文 = 現金 + 信用 + 未履行（+ 供給不足 + 未同定の内訳）。Σ納入 ≤ 供給。借方 = 貸方（`journal`）。ΣAR = ΣAP。現金恒等式 1e-6 兆円以内（S2）。

## 5. trial／commit／discard
試行ごとに `Session.trial()`、確定は `commit()`（重複確定拒否）、破棄は `discard()`。能力枝／需要枝を全反復で記録する。

## 6. C2補完条件（主系列と区別）
C2は主系列ではなく順序感度。現金履行閉鎖ではC1と枝が分かれる（2050年にGDP/能力 0.87 vs 1.00）ため、C2の完走は「主系列の成立条件」にしない。C2補完は `SPE_TRADE_SOLVE_YEARS=2049,2052`（停止年ごと追加）と当年由来の端点候補を試し、成立しなければ確定済み年までを感度として引き渡す。新しい一律停止条件は作らない。

## 7. 拒否条件
負値・NaN、供給超過の納入、請求書ID重複、条件未同定での信用創出、預金創造・自動融資・無条件信用・債務消滅・残差補完、許容緩和・強制確定、較正根拠のない診断値の政策成果調整。

## 8. 回帰対象
C1の30年成果（LATE／LATE_REPEAT／CONTRACT）を維持し、変更範囲（2049年以降の楔・税源・配分）のみ再計算。S1実体伝達、S2現金恒等式（1e-6）、S3財政区分、S4名目600／実質580アンカー、S5準備代理と日銀対向残高の併記を毎年確認。

## 9. SQ/F/N3限定比較へ進む最小条件（次回Workで確認）
(a) 楔が識別済み未履行のみになり、未同定繰延が別掲される。(b) 供給配分と履行台帳・税源発生が整合（保存則・対向記帳PASS）。(c) C1がSQで30年完走し、能力枝／需要枝の選択規則が共通。(d) 同一条件（同アンカー・同銀行順序・同日数）をSQ/F/N3で共有。満たす場合のみ同一条件の限定比較へ進む。F/N3の本計算は本依頼の範囲外。
