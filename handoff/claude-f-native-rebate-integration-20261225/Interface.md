# Interface（F還元のネイティブ統合）

## 追加・変更するファイル（`Code/native_overlay/`）
- `NativeRebate.py`（新規）：`Rebate`（原資・支払の計算）、`Adapter`（エンジンの既存`extra_transfers`フック：GOV→HH `f_rebate_cash_benefit`）。
- `AgentYear.py`（差分 `Overlay.patch`）：(1) エンジン原本の`gov_ext`から還元額を除外（還元は識別外の支出プラグに入らない）；(2) 年初に`Rebate.amount(year, 前年末の配分可能現金)`を1回呼び`adapter.amt[year]`へ設定；(3) 財政規則 `rules["CENTRAL"]["other_benefits"] += 還元額`（政府の現金給付支出）；(4) 年の確定時に原資年の値を`Rebate.record`；(5) `F_Rebate_Annual.csv`出力。
- 環境変数（既定OFF）：`SPE_F_REBATE=ON`、`SPE_F_REBATE_BASIS=SQ_CONS|TAX4_REF|TEST_POOL`（必須）、`SPE_F_REBATE_REF_CSV`（TAX4_REF、参照実行のTax_Sources.csv）、`SPE_F_REBATE_TEST_POOL`（TEST_POOL）、`SPE_F_REBATE_CASH_GATE=ON|OFF`（既定ON）、`SPE_F_REBATE_START`（2036のみ）。

## 接続と記帳
政策がF以外（SQ・N3）の場合は不活性（`F_Rebate_Annual.csv`は`INERT_NOT_F`のみ）。F：
1. 年初（確定済みの前年までの値のみ）：原資 = max(0, 原資年の比較値 − 基準値 − 重複超過)。還元額 = 原資の50%（ゲートON時は配分可能現金で上限）。
2. 試行内：政府→家計の取引（エンジン台帳`ART:f_rebate_cash_benefit`）、家計可処分所得に加算（エンジン`hh_beh`経路）、中央政府の`other_benefits`に加算（財政バランス・発行需要・資金不足の通常ルールに入る）。
3. 以降の消費・税収・資金繰り・金融勘定への波及は既存の年次不動点で内生に決まる（GDP後付け補正なし）。
4. 確定：原資年の比較値を`record`。

## 出力（実行ごと）
`F_Rebate_Annual.csv`：year, basis, gate, source_year, f_cash_source, ref_cash_source, overlap_excess, pool, rebate_entitled, available_cash, rebate_paid, deferred_for_cash, repayment_leg, status。他の85 CSVは既存スキーマのまま（Transactionsに`ART:f_rebate_cash_benefit`行）。

## 拒否（例外）
不正なフラグ値、基準未指定、開始年≠2036、TEST_POOL値欠落・負値、同一原資年の二重配分、原資年の値欠落、基準CSV不備。

## 制約
許容値（1e-8、PRICE_TOL 1e-12）・反復上限1800は不変。日銀自動引受0、BOP補填0、固定外の資金創出なし。F現金15・2051年の限定STOPは対象外（未実行）。
