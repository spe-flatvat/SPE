# Work実装引継ぎ (Claude → 後続ChatGPT Work) / F政策効果伝達経路
前提: 非採択・M20固定不変。以下は「接続候補と実行済み限定計算」であり、採用は別途Ownerが判断。係数は全て未較正=感度候補。

## A. 資本回復の財政力接続(最優先・実行済み候補)
接続点: `Capital.py schedule()` の `work = min(need_work, phys)` に第3項を追加。
`work_t = min(need_work_t, min(workforce, materials), funded_public_real_t / (cost_per_repair × public_share))`
- `funded_public_real_t = room_t / deflator_t`、`deflator = 名目GDP/実質GDP`(BACKGROUND)。
- R1: `room_t = max(0, mult×cap − need_bg_t)`、`need_bg = conditional_net_issuance + conditional_uncovered_accrual_need`(BACKGROUND、政策別)。
- R2: R1 − `crisis_drag_t`、`drag = max(0, −Δconditional_balance − Δ政府購入)`(COMPOUND−BACKGROUND)。
- `cap = 29.584`(全政策共通・未較正)、`mult ∈ {1.0, 1.7}`(1.7はF Annex §6の許容; 全政策に同一適用して感度とする)。
- 参照実装: `Code/Recovery_Funding.py::schedule_funded`(Capital.scheduleと同一assert・R0で厳密再現 max diff 0.0)。
- 除外条件: 公的購入は中央直接購入として1回のみ計上(GFSのPBは既存public_book経路)。資金不足は物理上限と区別(`funding_binding` と `physical_binding` を別列出力)。外生の政策別回復速度は設定しない。債券発行を条件付債務へ二重加算しない。
- 較正候補: capの根拠(現在はモデル内最大発行額)。物理上限は既存(workforce10, materials7, efficiency85%)を維持。調達能力(資源拡張)感度はR0の物理上限を動かす別系列として扱う。
- GDP換算: サロゲート `ΔGDP/bgGDP = b1·((service/1160)^0.4−1) + b2·reconDemand/bgGDP + b3·(multiplier−1) + c`(Surrogate_Fit.csv、政策別、C NEGの固定感度7ケースで較正、LOCO RMSE≤0.46%GDP)。実装時はランナー本体で再計算して置換すること。

## B. VAT事業者便益の需要化(次点・要較正)
接続点: f.json `business_total_fixed_volume_benefit_trn` のうち `household_wage_allocation_trn + VAT_induced_investment_trn×デフレーター` で追跡されない残差(`business_benefit_not_traced`、2055 C NEGで約6.3trn)。
候補式: `extra_demand_t = s × not_traced_t / deflator_t` を実質投資・消費へ、供給headroomで上限(`min(extra, headroom)`)。`s`は未較正(実験格子 0.10/0.25/0.50、F_Counterfactual_Bounds.csv)。C BASEで最大(s=0.5で累計+94trn=F−SQ増の31%)、C NEGは供給拘束年でほぼ0。
二重計上防止: 既存の賃金配分・誘発投資と排他にする(未追跡分のみに適用)。VAT価格/数量/現金の三重計上防止キーを維持。較正候補: 法人企業統計の価格転嫁率・設備投資/内部留保比。

## C. 未割当財源と共通条件付債務の連結
`total_unassigned_funding_trn`(約4.4trn/年)はF内部部分勘定。共通条件付債務の中央赤字に加えるか、財源の割当(国債/社会保険/地方)を決める必要。債券発行と支出を区別し、教育債の二重加算を避ける。

## D. 解像度統一(SQ/F/N3)
C4.2 Annualの`investment_real_trn`はF=政策増分のみ(F_Transmission_Annual.csv `f_investment_column_in_annual`)。F−SQ比較にはSQ総投資に対するF総投資へ揃える。比較時は同一列定義を強制。

## E. 未実行(根拠不足)と理由
政策別TFP・制度改革・供給歩留まり/ラグ(F15): 係数に外部根拠なし → 未実行。教育トリガー: 既存感度(+0.35trn)を再利用。Annex §6 120兆円債: 共通capの感度(1.7)としてのみ反映、経路そのものは未実装。免税閾値240万円(F10)・危機の需要崩壊型(F17): 未実装/未実行。Giniトリガー: 外部Gini入力が無く常に非発動。

## F. 検証手順
Run_All.sh → Verify.py(ALL_PASS)。実装後はR0再現(固定Capital_Annualと差0)、policy非依存でない回復差が財政由来のみであること、PB恒等(max<1e-9)、公的購入の1回計上を確認。
