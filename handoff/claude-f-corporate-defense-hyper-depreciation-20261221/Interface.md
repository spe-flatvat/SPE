# Interface.md — Work向け接続仕様（法人防衛付加税・ハイパー償却）

## 1. 置換箇所
既存の法人税（名目GDP比例、`tax_existing`）は**置換しない**。`corporate_year()`の出力 `tax_total`/`delta_accrued` を、`profit_bridge.step` の `tax_existing`（診断系列は別 `tax_mode`）へ渡す。会計CFC・実物資本は変更しない。

## 2. API（Code/corp_f.py、profit_bridge/tax_policy/fulfilment/f_baseは既存と同一バイト）
`surcharge(kind,tax,income,s)`／`surcharge_increment`／`schedule`／`deductions`／`hyper_delta`／`balance`／`apply_deduction`／`hyper_tax_change`／`corporate_year`／`settle`／`funds_link`／`vat_pool`／`CorpSession`。
入力: tax_existing、課税所得(プロキシ可)、法定率23%、適格コホート{供用年:費用}、耐用・加速a、基準kind(TAX/INCOME/None)、付加税率s、控除上限cap、繰越可否、ON/OFFフラグ。未定義の基準はNone（ゼロにしない）。

## 3. 年内順序
(1) 納品確定後に適格取得額＝q×投資受注×納品比（個別資産が識別できればその供用年別費用）をコホートへ追加 → (2) `corporate_year`（ハイパー控除→付加税の順。TAX基準は控除後税額、INCOME基準は控除後所得に課税）→ (3) `settle`（旧未払を先に返済、次に新規発生を現金上限内で納付、残りは未払）→ (4) 政府: 税納付Δを現金収入、未払は tax_receivable／企業 tax_payable → (5) `funds_link`: 企業投資可能資金Δ＝−納付Δ（投資は需要・資金・供給制約を通して別計算）→ (6) `CorpSession.commit`（同年二重確定は拒否）／`discard`。

## 4. 状態・税源保存則
状態: 繰越控除(carry)、未払(arrears)。税源保存則: 企業の投資可能資金Δ＋政府現金Δ＝0。旧未払の返済は新規所得・新規発生に算入しない。F消費税還元原資（`vat_pool`）に法人税を入れない。

## 5. S1–S5回帰・限定ネイティブ比較条件
OFF（フラグ偽）で既存法人税・全系列が不変（Checks C_OFF）。限定ネイティブ比較に必要: (a)付加税の税率・対象・段階・基準（所有者の制度決定）(b)ハイパー償却の率・適格資産・上限・繰越 (c)税務所得の定義と調整 (d)適格投資の供用年・個別資産 (e)SQ側の既存付加税の扱い (f)投資反応を需要・資金・供給制約へ接続する内生ブロック。本納品は静的診断で、ネイティブ30年統合・HTML更新は次回Work。
