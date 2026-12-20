# Interface｜金融法人の信用供給・流動性・資本・所得帰属（fin_credit）

## API（純関数）
- `step(x, params, state) -> (out, new_state)`：信用需要→審査（借手上限・資本・流動性）→承認→実行（貸出＋預金創造）→決済→返済・延滞・引当→資本制約付き配当。入力・状態は変更しない。契約 `Data/FIN_Credit_Contract.json`、独立手計算ベクタ `Data/FIN_Credit_Test_Vectors.json`。
- `attribute(paid, classes, holder_shares)`：FIN支払財産所得を所得種類と、種類ラベルで保有者が特定できる範囲（保険契約者・年金受給者→家計、直接投資再投資収益→ROW）に配分。残余は `UNATTRIBUTED`。総額保存。
- `Session(params, state0)`：`trial(year,x)`／`commit()`／`discard()`。同一年の二重確定はRuntimeError。年次反復では反復ごとに`trial`、収束後に1回`commit`。

## 既存式の置換点と既存経路OFFの保持
1. FINの貸出・債券・預金の既存経路（Balance_Sheets）は入力 `d_*_exist` として不変。`existing_credit_frame_on=true` なら新規信用は0で、既存経路と完全一致（F0で再現）。
2. 信用需要 `demand_nfc` は既存の信用枠・資金調達（F_fund等）がすでに賄う分を除いた未充足額（先行ONの `F_unfunded`）。二重計上防止のため既存枠ONでは使用しない。
3. FISIM: 新規貸出の利ざや部分は既存のFISIM（`gross_os_fin`）扱いを維持し加算しない（`fisim_margin_not_added`）。参照利子のみ財産所得。
4. 政府・ROWの資金調達（FIN保有債券の既存フレーム）は不変。S4b非採用、自動BOP補完ゼロ、制度間流用なし。

## 他モジュールへの帰還条件
- 企業投資：`approved_nfc`（承認・実行された借入で、借手預金として入る）と `rejected`。投資に反映するのは承認額のみで、拒否額は未充足のまま。
- 家計消費：`approved_hh`、`new_arrears`（延滞は債権を維持）。
- 財政：FIN支払税・配当は既存のJOINT結果を維持。政府資金調達枠は変更しない。
- 対外決済：`reserve_leak_memo`（モデル外部門で決済される準備預金流出のメモ。中央銀行による補填はしない）。
- 破棄条件：KeyError/ValueError（入力欠落・負値）は確定しない。

## 禁止事項（実装で守られていること）
無制限融資、無根拠な中央銀行補完、強制貸出、債務消去（延滞は債権維持・引当のみ）、預金を銀行の自由資金とみなす処理、利益の残差補正、銀行と識別不能集計の同一視（FINは集計として扱い、BOJ部門別は参考表）。
