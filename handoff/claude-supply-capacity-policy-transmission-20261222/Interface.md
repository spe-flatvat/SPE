# Work接続仕様（Interface）— 供給能力形成・政策伝達

純関数は診断専用（既定OFF・状態なし。`AssetLedger`のみ試行→確定の台帳）。None＝未識別（0扱いしない）。GDP式・係数・技術成長・弾性は変更しない。

## 関数（`Code/supply_cap.py`）
`employed_by_band`／`raise_rates_to_reference`（上限診断）／`labor_log_effect`／`capacity_log_effect`／`formation_split`（更新・拡張・不足）／`capital_path`（範囲別資本の再導出）／`pension_exposure`／`window_status`／`demand_excess`／`AssetLedger(enabled)`（`trial`→`commit`/`discard`、同一資産ID二重拒否、OFFで常に0）。

## 次Workへの最小比較（提案のみ、未実行）
政策入力→主体行動→実現量→次期状態の順。比較はANCHORのSQ・F・N3共通個人税・N3置換100%の4系列。
1. **OFF**：既存87系列（R0含む）と実バイト同一であること（回帰条件）。
2. **ON-1 資本範囲整合（単独）**：既存B11-2の`all_2020_2024_envelope90`（K0=3.6605×580、減耗0.07348）を実行時パッチに用い、実現形成（住宅含む）は不変。新係数なし。比較指標：実質GDP、供給能力、資本期末、更新／拡張／不足、潜在需要超過、家計実質代理、財政未充足。固定入力再導出（本件）との差が内生応答。
3. **ON-2 資本範囲整合（別案、条件付き）**：非住宅ストックを維持し、実現形成から住宅・NPISH投資を除く。実行には出力追加（下記）が必要。
4. 労働・公共資本・技術のONは、観測から識別できる入力（年齢別就業率の将来経路、公共資本の弾力性等）が固定されるまで作らない。

## 出力追加（モデル本体・GDP不変）
`HH_housing_inv`・`I_gg`・`I_npish`の実質値、`RAT_unrealised_C_hh`／`RAT_unrealised_I_hh`／`RAT_unrealised_I_firm`、`m_ratio`、年齢性別区分の就業者数、`skill_factor`。

## 回帰・保存則
OFFで87系列実バイト一致／資本ロール K_close=K_open×(1−δ)+形成(+修復−損傷)／形成=更新+拡張、減耗=更新+不足／同一資産の二重加算なし／需要超過は実現GDPに加算しない。禁止事項（係数の根拠なき変更、政策固有GDP補正、残差埋め、全87系列再計算、GDP式の置換、政策順位）は維持。
