# 根拠・固定版・未確認事項

## 1. 調査の依頼と範囲

- 依頼書：`handoff/chatgpt-engine-v5-v6-v7-comparison-request-20270101/Request.md`（固定Commit `e869c393ead3fee98e8cc090553b91bd71e563a4`）
- 行ったこと：固定原本の読取り、設定の比較、呼出経路の限定的な静的確認、既存の出力CSVの集計。
- 行っていないこと：エンジンの実行、長時間計算、全面再検算、コード変更、main書込み。

## 2. 固定参照表

| 対象 | Commit | パス |
|---|---|---|
| v5仕様 | `6f4f767e235d4216809ee4ca24a965ea20611513` | `specifications/SimulationSpecification_v5.md` |
| v6仕様 | `68aec7f5f3eabeacb1fdeb88c1ba2fec04e00468` | `specifications/SimulationSpecification_v6.md` |
| v6実装 | `e2238922193107f204805d9f25d6ddd6f764eced` | `engine/prototype.py`、`engine/m5`〜`m18` |
| M20基準版（中間） | `cd7034983ebf857f7f1b343e87b9d16bdaaef4a0` | `engine/baselines/f-sq-n3-20261130/` |
| M24 V1.0（中間） | `5b03c4e0ce8d91f8cb943c479c719f6fe1f8e1f1` | `engine/m24_v1/` |
| 統合研究（中間） | `00f6ea50ebf9057525ca277c704f6b38080291eb` | `handoff/chatgpt-v1-integrated-research-plus-20261231/` |
| v7統合候補 | `b2b14e967b7ed37d994f504fbdddd1e70c6ab78c` | 統合候補の納品 |
| v7最終実行 | `41f11002c4629b8753d29b519f4144f3f080845a` | `handoff/chatgpt-v7-final-execution-20261231/` |
| v7生CSVの一部 | `e2a357dcb0527fd9b821ab1b39614cc86d5b2227` | `handoff/chatgpt-v7-final-integration-20261231/raw/` |
| v7最終格納資材 | `fe09cb5fd21de88af6df832cdb941cc21f6db590` | ― |
| v7正式Acceptance | `62ef3516e5cc2b7c3332abb7debb5446c4e61d10` | ― |
| 正式v7.0 main | `d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74` | `engine/m24_v7_candidate/` |
| Claude独立検算 | `01827768a64b899ac1a9da32101719894b5e9166` | `handoff/claude-v7-final-independent-20261231/` |
| 生産・物価・所得の固定部品 | `2d4a70abcfcff916b1980c7176d4e1358d06f061` | `handoff/rp024-b10-3-price-nominal-real-dynamics-20261216/{Growth,Price,Income}.py` |

以下、`R/` は `engine/m24_v7_candidate/Runtime/bank_cb/`（main d8ccf8cd）。

## 3. 版の特定の根拠

- リポジトリのパスに「Engine v5」「Engine v6」と名付けた実装は見つからない。v5・v6の名は仕様書と移行報告（`MigrationReport_v5_to_v6.md`、DecisionLog DL-009・DL-011）にある。
- v6実装の特定：2026-11-09にOwnerが「v6ベースエンジン」と呼んだ対象がM5〜M18の基盤であること（Project内の引継ぎ記録。固定Commitではない）と、M5〜M18・仕様v6が `e2238922` から `d8ccf8cd` まで変わっていないこと（差分が空）。
- 別の候補：M20固定基準版を「v6」と数える読み方もあり得る。M20は政策3案の計算を持つが、版名の裁定が無いため中間段階とした。この読み方を採ると「v6は政策比較ができない」は当てはまらない。

## 4. 根拠一覧

根拠の種類：**コード**（実装を読んだ）、**出力**（固定CSVを本調査で集計した）、**仕様**、**報告**（納品文書の記載。本調査では再計算していない）。

| 番号 | 内容 | 種類 | 参照先 |
|---|---|---|---|
| E1 | v5の5案、初期値、政策効果の手入力、アンカー、危機、2055年結果。リポジトリに計算コードは無い | 仕様 | v5仕様 §1〜§10 |
| E2 | v6仕様はF-Scenarioを定義。N3・R4・Noble・SQは見出し中心。M1〜M17完了、M18は中断 | 仕様・報告 | v6仕様 §4、`ProjectStatus.md` |
| E3 | v6実装は年次の成長率式。m7/m8は2027〜2029年の暫定入力、政策効果0、移民0。政策別シナリオ無し | コード | `engine/prototype.py`、`m7_annual_runner.py`、`m8_scenario_runner.py`、`scenarios/m8_baseline.json`、`m14`、`m17`、`m18_evaluate.py` |
| E4 | M20：F/SQ/N3の固定基準版。同一再実行で121出力一致、推計の妥当性は未検証 | 報告 | M20の README・`evidence/Report.md` |
| E5 | M24本線（`arm=FINAL50`、24ケース、2027〜2055年）：`bank_credit`>0の年があるのは22ケース（G0_TW_P_SQ・Fは0）。`firm_formation`が0の年があるのは GM_CP_P_F・GM_CP_P_N3 の各1年 | 出力 | `engine/m24_v1/Data/Annual_Comparison.csv`。`bank_credit` は各年の新規与信承認額 `approved_total`（`f1520fc5b5185c7c0daf0a30d9ddcc26b72e6d38` の `handoff/chatgpt-post-m24-final-integration-20261229/Code/audit.py`） |
| E6 | v7はM24の固定依存（437件）を組み立て、パッチを順に当てる構成 | コード | `run.sh`、`code/Apply.sh`、`config/Fixed_Dependencies.csv` |
| E7 | 修正前はFが2046年に停止（予定0.356535に対し支払0／−0.5%は0.882889対0.108292）。LEDGERガードで修正、6ケース完走 | 報告＋出力（完走） | `Integration.md`、`Owner_Ruling_Receipt.md`、`data/Run_Status.csv`、`code/F_Ledger_Guard.patch` |
| E8 | 初期の需要／能力 1.0818→1.0096。N3の長期研究で2058〜2060年以降に信用拒否と投資0。研究条件 | 報告 | 統合研究 `Report.md` |
| E9 | 6ケース全年で `credit_execution`・`credit_approval` の最大0、延滞0、償却0。企業借入592.144兆円で不変、家計借入397.773→126.832兆円（SQとN3で同一値を確認）。企業の自己資金／企業投資の最小は1.92〜2.87倍。投資0の年なし | 出力 | `data/Annual.csv`、`raw/X_<case>/{Credit_Annual,Kernel_ON_Annual}.csv` |
| E10 | N3の外貨枯渇年、輸出未収、Fの予定・支払・繰延 | 報告（最終実行と独立検算） | 最終実行 `Report.md`、独立検算 `01827768` |
| E11 | 6ケースの共通設定112個、政策別の差分。成長率、SQ輸出経路、消費・価格・銀行などのスイッチ | コード（設定） | `config/Representative.txt` |
| E12 | 人口系列は `SQ_Annual_Population_Labor_…csv` を全政策で読込（`R/AgentYear.py` `plotless_demography`）。2055年人口は6ケースとも104,653,200、労働は3政策同一の系列。`desired_volume/capacity` はSQ・F 1.007〜1.124、N3 0.942〜1.051。`real_volume<capacity` の年数はSQ・F 0、N3 24（0%）／4（−0.5%） | コード＋出力 | `data/Annual.csv`、`Kernel_ON_Annual.csv`、`config/Population.csv` |
| E13 | v7.0のパッケージとM24 V1.0に "gini" の文字列が無い | コード（検索） | `engine/m24_v7_candidate/`、`engine/m24_v1/` |
| E14 | 政府の利払／期首債務は 0.00693（2027）→0.00697〜0.00701（2055）。`bond_model_coupon` 0.00698、`deposit_model_rate` 0.003、`SPE_CB_RATE=.0175` | 出力＋コード | `Debt_Roll_Annual.csv`（ZERO_SQ・ZERO_N3・M05_SQ）、`R/Household_Parameters.json` |
| E15 | 賃金総額＝労働分配0.6×580×(生産性指数^0.5)×労働指数×物価×調整＋前年需給差。賃金反応の研究候補は不採用 | コード＋報告 | 固定部品 `Income.py` `formation`、`R/AgentYear.py` の呼出し、v7統合依頼 |
| E16 | 検査 120件＋F 40件がPASS。会計恒等式・非負・規則の検査 | 出力 | `data/Checks.csv`、`F_Checks.csv` |
| E17 | 能力＝580×技術×阻害×((資本−損傷)/基準資本)^0.35×労働指数^0.65。期末資本＝期首−減耗−損傷＋実現投資＋復旧 | コード | 固定部品 `Growth.py` `Production.open/close`、`R/CapitalScope.py`（減耗率0.07348） |
| E18 | 目標資本と発注、収益性の調整（`INVEST_RETURN=ONCE`）、資金の上限 | コード | `R/AgentYear.py` `struct_orders`、`R/InvestmentResponse.py` `target`、`R/CorporateFunding.py`、`R/StagedNFC.py` |
| E19 | 複合危機（台湾2027・南海2031＋背景）、資本損傷、`RECON=FUNDED`、資本財価格ショック | コード | `R/NativeRisk.py` |
| E20 | 物価上昇率＝外部0.5×基準＋慣性0.25＋需給差−遊休＋単位労働費用0.15−生産性0.05＋ショック。需給差の項は `STRUCT_PRICE=0.08` に置換 | コード | 固定部品 `Price.py` `DomesticPricePath.begin`、`R/StructPrice.py` |
| E21 | 所得履歴の加重平均×消費性向、現金・預金・債券の上限 | コード | `R/NativeHousehold.py` `consumption`、`R/household.py`、`R/InitialAlign.py` |
| E22 | 配当規則 | コード＋設定 | `R/NativePayPolicy.py`、`R/Enterprise.py` |
| E23 | 銀行の与信審査・流動性・自己資本・国債引受 | コード | `R/NativeCredit.py`、`R/credit_engine.py`、`R/NativeBank*.py`、`R/NativeCB*.py` |
| E24 | 政策別の税率（`rate_sq`・`rate_f`・`rate_n3`）、N3の個人課税と引上げ前審査 | コード | `R/tax_policy.py`、`R/n3_tax.py`、`R/PersonalTax.py` |
| E25 | 国債の満期・借換・償還 | コード | `R/NativeDebtRoll.py`、`R/NativeSurplusRedeem.py`、`R/NativeGov.py` |
| E26 | 対外の受払・資金調達。還流はBASEでOFF（`run.sh` が `SPE_RESEARCH_FX_RECYCLE` を解除） | コード＋裁定 | `R/NativeROW*.py`、`R/ExportDemand.py`、`research/FX_Recycle.patch`、`Integration.md` |

## 5. 原本との照合

E9・E12・E14で使った生CSVのうち24ファイル（6ケース×`Kernel_ON_Annual`・`Credit_Annual`・`Risk_Events`・`Policy_Tax`）は、v7の `data/Raw_Index.csv` のSHA-256と一致（不一致0）。`Debt_Roll_Annual.csv` など他の生CSVは、独立検算時に取得した固定原本を使ったが、本調査ではSHA-256を再照合していない。

## 6. 未確認事項（PASSとしない）

1. v5の当時の計算スクリプトと実行環境。仕様書の結果表は本調査で再計算していない。
2. v6実装の再実行。コードの読取りだけで判断した。
3. v7.0で信用申込が0になった原因の分解（初期預金、投資規則、配当規則などのどれか）。
4. 家計借入残高が、申込も返済記録も無く減る仕組みの特定。
5. 到達可能性の確認は「読み込まれ得る」範囲の上限で、各分岐が実際に実行されたことの証明ではない。表の「未作動」は出力値に基づく。
6. 係数（資本の弾力性0.35、価格式の係数、消費性向など）の実証的な妥当性。
7. 2055年より先、平時・単独危機でのv7.0の挙動。
8. Project内にはv5の後年の再実装（`SPE_5case_recompute.py`）があるが、固定Commitの原本ではないため根拠に使っていない。

## 7. 変更していないもの

main、Engine v7.0、正式裁定、DecisionLog、RP-023・旧M19–25のHOLD。本書は正式Acceptance、Finding Close、Freeze、Canonical化ではない。
