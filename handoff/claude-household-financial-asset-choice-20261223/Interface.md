# Interface: 共通家計の貯蓄・金融資産選択・国内外資金配分 (hhasset.py)

状態: default OFF（`hhasset.ENABLED=False`）。モデル本体・UI・native・固定Workは変更しない。純関数のみ。単位: 兆円。

## 1. 挿入点（時間段階）
1. 年初: 前年確定の預金残高・確定所得（可処分所得＝その年に確定した現金受取のみ）を `household_funds` に渡す。
2. 年内: 契約債務返済(貸出元利) → 生活費 → 流動性床 → 残りが「投資可能資金」。`order="LIVING_FIRST"` は診断用。
3. 資産需要: `asset_scores`（期待超過収益−リスク罰則、負は0）→ `target_weights` → `desired_purchases`（投資可能資金×投資比率×重み）。観測構成 `reference_weights` は参照のみで強制しない。
4. 取引相手: `execute(desired, supply, approval, buyer_cash)` が資産ごとに min(希望, 供給, 承認) を取り、買い手現金で按分制約。未充足は unmet に記録し、預金のまま残る（資金は生成しない）。
5. 売却: `sell` は買い手と決済根拠がある場合のみ。保険・年金は `insurance_free_cash`=0。
6. 評価益・期待収益: `valuation`/`expected_income` は現金を動かさない（memo）。
7. 外貨・海外資産: `foreign_demand` は通貨・供給・決済根拠のどれかが無ければ需要のみ保持し実行0（LIMITED_STOP_DEMAND_ONLY）。BOP残差補填・自動調達は行わない。
8. 台帳: `purchase_entries`（NEW_ISSUE=新規発行、SECONDARY=既発資産の持分移転）と `balanced`。`TrialLedger` は stage → discard/commit、commit済みIDの再stageは PermissionError（年次繰越は commit 済みのみ）。
9. 年末: `close_deposit` が預金を閉じる（負なら例外）。

## 2. 入出力
入力: opening_deposit, confirmed_income, living, debt_due, floor, mu/sigma/rf/lam(人工), invest_share(人工), supply/approval(取引相手側), buyer_cash。None は未識別として扱い0に置換しない。
出力: pool, debt_paid/unpaid, living_paid/unpaid, floor_kept/shortfall, investable, desired, executed, unmet, foreign status, 預金残余。

## 3. 他主体との接続
- 銀行: supply/approval は銀行側の与信・引受余力から。信用創造の恣意的上乗せはしない。
- 企業: 既存の資金調達計画・候補A（会社契約優先）を維持。企業の新規発行の家計向け供給は `remaining_supply(total, firm_fixed_acquisition)` で、固定統制（ROWなし／現金15／現物交換）の企業取得を差し引いた残りのみ。取得が供給を超えれば例外（二重計上防止）。
- 政府: 国債は政府発行計画・日銀自動引受0。家計需要は政府の発行額を超えない。
- ROW: ROWの特定現金決済・S1を維持。海外資産は上記STOP。
- 制度間資金流用・BOP自動調達・日銀自動引受は禁止のまま。

## 4. 政策共通性・OFF回帰
SQ/F/N3共通個人税/N3置換100% で同一関数・同一人工パラメータ。ON/OFFの差は家計の資産配分のみ。OFF時は既存出力とバイト同一でなければならない（本納品はnative未実行のためINFO。ON実装時の必須回帰試験）。

## 5. ON側の反証条件（いずれか成立でON不採用・差戻し）
預金残余が負、investable ≠ executed+残余（1e-8）、執行が min(希望,供給,承認)超過、買い手現金超過、企業の固定取得との合算が供給超過、保険・年金から現金発生、評価益で現金が動く、外貨執行が根拠なしで>0、未来情報（当年の未確定所得）の使用、trial discard後の残存、commit済みIDの再stage、許容誤差1e-8・反復上限1800の緩和。

## 6. 代表30年計算→4政策比較へ進む条件
(1) 家計期首BS（預金・債券・株式投信・保険年金・海外・借入）がモデルで保存されること（現Workは HH_disposable と現金消費のみ出力）。(2) 家計の債務返済スケジュール、(3) 期待収益・リスクの根拠（未較正なら人工感度のみ）、(4) 外貨・海外資産の通貨・供給・決済根拠、(5) 取引相手の供給・承認の出所、(6) OFF回帰バイト同一、(7) 既存STOP（SQ現金15の2048年、N3置換100%現金15の2054年）を解消・隠蔽しないこと。比較は採用基準・順位付け・高GDP分岐選択を伴わない。
