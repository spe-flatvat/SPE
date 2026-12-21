# Interface.md — Work向け接続仕様（教育・土地・不動産）

## 1. 入出力・API（Code/edu_re_base.py ＋ 前回 f_base / tax_policy / fulfilment）
入力: 取引種別kind、請求書(delivered/cash/credit)、税率(rate_f)、段階(broaden_share_f)、`in_existing`(True/False/None)、θ・ρ0・φ(Noneで未識別)、policy_includes(資産譲渡の課税要否。Noneで未決)。
出力: 新規税の発生・収納・未払、仕入控除・損税解消・還付債務、`duplicate_removed`、状態コード(NEW/IN_EXISTING_BASE/UNIDENTIFIED_OVERLAP/BASE_UNIDENTIFIED/CREDIT_UNIDENTIFIED/UNIDENTIFIED_POLICY/NO_NEW_TAX)。

## 2. 年内順序
(1) fulfilment.Session.trial → 納品確定（供給配分・信用履行）→ (2) 請求書ごとに`accrue_sale`（新規候補のみTaxLedger、旧債回収・未納品は0、同一請求書重複は拒否）→ (3) 既存識別VAT（vat_year）との重複は`in_existing`で処理（True=増分0・重複除去、None=区間保持。モデル側で非課税カテゴリ・帰属家賃が識別済みベースに入っているかをCollectで特定）→ (4) 仕入控除は納品済み課税仕入のみ（θ=Noneなら控除未識別）→ `vat_return`で納付/還付債務 → `RefundLedger.pay`は現金上限（自動調達なし）→ (5) 2036年以降のみ`pool_from_identified`>0のとき`RebateLedger.plan`（前年確定現金差、50:50）→ commit（commit_tokenで二重確定拒否）／discard。

## 3. 対向記帳・税源保存則
TaxLedger.entriesを使用: 買手.deposit CR／売手.deposit DR→納税で売手 CR・GOV DR、未払は売手.tax_payable／GOV.tax_receivable。還付債務はGOV負債として別科目、支払は現金上限。税源保存則: 新規税＋重複除去＝広基化前提の全額（`overlap_increment`で恒等）。資産譲渡・帰属家賃・非市場はGDP・消費に加算しない。SQ消費税の未識別残余は据置。

## 4. 回帰条件（S1–S5）
OFFで全関数0。SQ・F既存系列は本関数を呼ばない限り不変。医療の46/59%診断は維持し他部門へ流用しない。新規系列は診断で固定結果と混在させない。

## 5. 限定30年比較への接続条件
(a) 教育の授業料等/塾等の内訳、実際家賃、土地・建物取引額の一次統計、またはNone維持の明示、(b) モデル家計消費に非課税カテゴリ・帰属家賃が含まれるかの特定（Collectで構成別集計）、(c) 資産譲渡の課税要否の所有者決定、(d) 特定収入・補助金の控除調整規則、(e) F還元の基準線とプール定義、(f) SQ消費税残余の扱い。ネイティブ統合・法人防衛付加税・ハイパー償却・N3は範囲外。
