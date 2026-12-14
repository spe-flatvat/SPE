# 状態・更新・出力の固定対応

| 対象 | 固定パス・関数・行 | 単位、更新と境界 |
|---|---|---|
| F通常資本・政策資本 | 6ffd83bb2ce4944ea59690b63e93aca1f6826c40 / handoff/f-text-aligned-20261117/SPE_F_Text_Model_DRAFT_20261117.py、firm_policy 88–106、run_path 161, 218–255 | 通常資本はcoreY×capital_ratio。政策Iの名目投資目標をcoreDで割り翌期在庫へ。I平滑化0.6、K初期0、年減耗0.05、資本サービス係数0.10。今期Iは需要、次年は減耗後Kを通じ供給 |
| 教育施設・労働 | 同コミット / handoff/f-education-20261121/Model.py、Education.step 21–107、patched_engine 132–149 | 施設支出は再配分控除後に実質化。固定施設台帳は減耗0.05。学校技能成熟8年、訓練1年、技能減耗0.02（Inputs.json）。技能労働者相当と訓練時間・在学機会費用から純有効労働を更新。施設台帳は人員に再加算しない |
| F健康 | 同 / handoff/f-common-endoflife-finalization-20261121/Model.py、patch 25–43、FMedical.py 136–153 | 健康改善−受診抑制損失を有効労働に。医療付加価値は国内・中間投入・置換・資金費用を調整。設備とサービスを分離 |
| F投資残余 | e376d44ec88eafc4e4a1ca5184f2c6d2da184cc9 / handoff/chatgpt-f-vat-transmission-addon-20261210/VAT.py 4–16、afa4cfd7c39bb146fc405811a3d964af48404054 / handoff/rp024-model-integration-recalculation-20261214/Run.py 78–106 | 価格・賃金・先行投資に帰属済みの額を除いた名目残余の0.25を投資ターゲット。設備稼働・R&Dの個別生産性を仮定しない |
| N3政策・追加企業資本 | 6ffd83bb2ce4944ea59690b63e93aca1f6826c40 / handoff/chatgpt-n3-native-vs-diagnostic-separation-20261123/Resolved_Separation_Runtime.py.txt、simulate 1–29, 56–87 | KとprivKを別更新、供給は両ストックと成熟したpubK。供給上限はt.coreY＋供給＋slack＋教育水準。追加公共権限は固定ゼロ。人口・労働・成長経路の独立政策弾性は未較正 |
| N3雇用 | 同 / handoff/chatgpt-n3-f-parity-implementation-20261122/Components.py 28–42、handoff/chatgpt-n3-gdp-gap-causal-attribution-20261123/Attribution_Runtime.py 36–72 | public_added_jobsの家計・公費を保持。有効労働診断の人数をコアに機械加算する新規式は今回適用しない |
| 共通非労働成長と基準SQ | 0311d99ee2efe96591c2f592167d5f0c742a71b9 / handoff/claude-supply-side-audit-n3-gap-20261203/Code/Runtime_Sens.py、adapt 29–51、run_n3 287以降 | Cは共通成長累積×リスク倍率、Aは年次ショックを成長率に織込む。TFP・人的資本・設備更新それぞれの寄与を抽出した推計値はN/A |
| 危機資本と生産 | 5fa8272deacc7adc14b9229e66a8e55cc3ec73d5 / handoff/chatgpt-capital-recovery-addon-20261207/Capital.py 12–90 | 物的プール1160兆円、減耗4%、台湾2.5%・南海9%の資産毀損、サービス弾性0.4。部材7と人員10、修復効率0.85、輸入20%・置換25%。共通サービス差と政策Kは別勘定 |
| 実現GDP・価格・財政 | F run_path 243–254、N3 simulate 29–60、9b687e8c56206df5f28eb7eb9b06651f74f46204 / handoff/chatgpt-common-integrated-runner-20261211/Run.py 267–410 | min(希望需要,供給上限)。未充足による価格圧力が名目値・税・資金室に波及。前年R0物理残高で枠区分、当年名目GDP・デフレータ。未充当を直接歳出カットに変換しない |
| 今回の施設切替候補 | Facility.py、instrument | 一般Kで施設に帰属する平滑化タグのサービスを控除し、施設専用実物台帳の前年末国内分サービスへ置換。固定の0.10と両減耗0.05を継承。施設支出と技能は維持、初期0、供給だけの恣意的な加算係数なし |
