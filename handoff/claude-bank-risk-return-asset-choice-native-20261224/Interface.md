# 接続点と切替（既定OFF）

| 環境変数 | 値 | 接続先 | 内容 |
|---|---|---|---|
| `SPE_BANK_RISK` | 未設定／OFF（既存）、BOOKED | NativeChoice.portfolio の資産評価ループ | 貸出（NFC）と国債に同一の評価（`credit_choice.evaluate`）を計上金利で適用。貸出: 利率0.0061、調達費0.0056、デフォルト確率＝前年末の新規NFC貸出の延滞割合（下限0.001、lo格付は max(0.02, 当値)、hi格付0.001）。国債: 利率0.00698、調達費0.0056、損失0。ROW・家計貸出は従来の表のまま |
| `SPE_BANK_RISK_PD` | 未設定／ARREARS、FLOOR | 同上 | FLOORはデフォルト確率を下限0.001に固定（利回りの効果だけを見る感度） |
| `SPE_EXPECT_FORM`（前回） | LAST、MEAN3 | 企業の期首期待営業現金 | 前回E。本実行はOFF |
| `SPE_BANK_ALLOC`（前回） | SCORE、PRORATA | NativeBank.portfolio | 前回A。本実行はOFF |
入力（意思決定時点）: NativeCredit が選択辞書に `nfc_arrears_open`・`nfc_incremental_open`（信用セッションの期首状態＝前年受理済み年末）を追加。当年試行の結果は使わない。
タイミング: 注文（要求）→ 審査（既存credit_screen、借り手上限）→ 承認（流動性・資本・要求額の枠内、期待純収益の順）→ 実執行（既存の政府債市場）→ 決済。承認と執行は一回記帳で、二重記帳なし。
出力: 追加列なし（OFFのバイト一致を守るため）。判断の再計算は Results/Decision_Trace_2034_2040.csv の式（利率−調達費−デフォルト確率×0.5÷5）で行う。
前提: `SPE_COMMON_FINANCIAL_MARKET=ON`、家計資産選択ON、候補A・S1・ROW識別会計、`SPE_BANK_STRUCT=L3`、`SPE_CREDIT_CHOICE`（M22 Representative と同じ）。
不変: 許容誤差 1e-8／1e-12、反復上限1800、流動性・資本・要求の上限、政府発行枠、日銀自動引受0、BOP補填0。
限定ON事前判定案: OFFが前回基準とバイト一致、30年完走、C04–C07・C11 PASS、再実行バイト一致。採用基準ではない。
