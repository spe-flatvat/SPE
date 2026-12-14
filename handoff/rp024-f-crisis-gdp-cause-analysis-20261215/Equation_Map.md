# 固定コードから実行時変数まで

| 経路 | 固定Commit・パス・行 | 実装式・単位・伝達 |
|---|---|---|
| 危機の直接ショック | e6419dff732f978af58eb4f2573fecd13c6c075b / handoff/chatgpt-compound-risk-addon-20261206/Run.py 52–73, 76–107 | 台湾・南海の回復列を乗算。統合時は資本分離後の残存ショックを用いる |
| 資本との重複処理 | 5fa8272deacc7adc14b9229e66a8e55cc3ec73d5 / handoff/chatgpt-capital-recovery-addon-20261207/Capital.py 12–62, 65–90 | 残存率70%/55%、共通背景SQのY/coreYで換算。供給は資本サービス比から、復旧純需要は工事費から輸入・置換を控除しfiniteへ |
| GDP方程式のF実行入口 | 6ffd83bb2ce4944ea59690b63e93aca1f6826c40 / handoff/chatgpt-sq-baseline-contract-three-scenario-recalculation-20261123/Three_Scenario_Worker.py 23–58 | LATEST_F選択、教育・医療を順次差し替え、最終run_pathをトレース |
| F生産・供給上限 | 同6ffd83b / handoff/f-text-aligned-20261117/SPE_F_Text_Model_DRAFT_20261117.py 223–252、固定ランナーの動的置換後 | desired = coreY + absorption×supply + C + I + education_nom/coreD + education_level + finite + 教育医療サービス/coreD。capacity = coreY + supply + slack×coreY + education_level。Y=min、unmet=max(desired−Y,0)。実質兆円。家計・投資は前期状態を含む |
| F教育・サービス | 同6ffd83b / handoff/f-education-20261121/Model.py 21–107, 132–146 | 旧教育支出・有限成長仮説の対象設定を無効化し、school_service_net×国内比率を名目サービス、施設を投資、奨学金を現金と需要へ別計上 |
| F医療・サービス | 同6ffd83b / handoff/f-common-endoflife-finalization-20261121/Model.py 25–43、FMedical.py 139–153 | 粗サービス×国内×付加価値×非置換から他歳出置換を控除。サービスは名目/coreD、資産・雇用・医療家計は別経路 |
| F家計・VAT | ceb73d8ae8e2fc5bf5adb77492e9c1d0df74c714 / handoff/chatgpt-c4-3-household-correction-20261209/Household.py、e376d44ec88eafc4e4a1ca5184f2c6d2da184cc9 / handoff/chatgpt-f-vat-transmission-addon-20261210/VAT.py 4–16 | 29セル現金×MPCを目標消費へ、VAT残余の25%を名目投資目標へ。固定Schedule.pyの価格・税率・家計保険料設定を継承 |
| C5その他需要 | e18b87ad32d9a70d8c7b061bffb7f98b193bcf30 / handoff/chatgpt-c5-addon-20261203/C5.py 101–128 | `GDP_F−GDP_SQ−Δcore−a×Δsupply−ΔC−ΔI`。供給制約で未実現になった需要も差し引かれる |
| 財政・資金室の連結 | 9b687e8c56206df5f28eb7eb9b06651f74f46204 / handoff/chatgpt-common-integrated-runner-20261211/Run.py 267–328, 332–410 | 当年名目GDP基準枠、前年R0残高、当年物価・資金需要。追加利払いは期首債務。未充当は直接歳出削減しない。復旧経路のみ物理量へ戻る |
