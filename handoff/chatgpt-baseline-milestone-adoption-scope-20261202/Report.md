# SPE｜11月30日基準成果 正式Milestone先行格納・採用範囲確認

Version: 1.0  
Status: 調査完了／採用候補  
Last Updated: 2026-12-02（JST）  
Updated By: Project Owner（文書所有者。調査・起草はChatGPT Work）

## 1. 判定

**条件付きで先行格納可能。** 推奨対象はF／SQ／N3の固定開発基準。現行の11段を起動する4ファイルと、その結果・来歴を示す8ファイルを、既存正式資産を置き換えず単独ディレクトリに格納する。実行には元リポジトリの固定履歴が必要。固定依存339件・41コミットを新規Git環境で取得し、全339件のサイズとSHA-256を照合した。4つの固定worktree生成と、別ディレクトリに置いた入口の `--help` 起動、初期化時のGitRead shim生成と11段設定の読取を確認した。全段の実行可能性は固定11段・121件一致の既存実績と、今回の移設前提確認に基づく。移設後の全段実測は今回行っていない。

M19〜25／RP-023について、実トレースの固定入力と展開ランナーを確認し、HOLD対象のControl Contract候補、Slice A、RP-023候補文書を使う経路は確認されなかった。先行格納の判断範囲は下記の固定計算基準に限る。正式M18評価への接続、対象HOLD資産の取り込み、RP規範の発効を含む場合は、それぞれの既存条件が適用される。M19–25／RP-023 HOLD、RP-024 PENDINGを維持する。

## 2. 既存構造と格納案

| 観測 | 採用判断 |
| --- | --- |
| mainの固定先端は `5804388482864af08204ba0d0e76a46206dacdbd`。M10の `engine/m10_results.py` などは `1358b1c3060319ebae4e08257ee50b513d6b8c86`、M18の `engine/m18_evaluate.py` は `e2238922193107f204805d9f25d6ddd6f764eced`。正式記録の例は `specifications/M18-R2_Regression_Acceptance.md` と `specifications/M18-R3_Static_Compatibility_Acceptance.md`。全Milestone共通の専用ディレクトリ慣例は確認できない。 | 既存M番号・モジュールを流用する根拠なし。固定日・施策名で識別するパスを使い、M番号の割当はOwner留保。M19〜25との番付上の関係を作らない。 |
| mainの `docs/Workflow.md` §§2–5 はmainをCanonical Sourceとし、Owner-confirmed Snapshot、既存レビュー・更新手続を規定。`docs/DecisionLog.md` DL-010とDL-012、`docs/SPE_Documentation_Standard.md` Header Rulesも確認。 | 正式格納先の第一案は **`main:engine/baselines/f-sq-n3-20261130/`**。現mainに `engine/baselines/` はないため、新設案。新規パスへの追加で `engine/m18_evaluate.py`、政策、仕様、既存handoffを変更しない。正式追加の承認・適用される既存レビュー手続・記録範囲はOwner指定に従う。 |
| 第二次Milestone宣言§§4–6は対象外の独立開発の継続を認め、正式採用は既存Owner条件に従う。前回調査も両HOLDの一律先行根拠を確認していない。 | mainへの追加前に差分を準備する場合は、Owner指定の作業ブランチ上の同一パスを用いる。この段階は正式格納の候補。mainへ追加する場合も、本基準に取り込む過去の証拠・診断・DRAFTの元の資格は保つ。 |

[固定main](https://github.com/spe-flatvat/SPE/tree/5804388482864af08204ba0d0e76a46206dacdbd) · [第二次Milestone宣言](https://github.com/spe-flatvat/SPE/blob/76ae73efbbb821f40b25dd639f7aa8ca12f76cc1/handoff/SPE_Second_Milestone_Declaration_20261114.md) · [前回調査](https://github.com/spe-flatvat/SPE/blob/34a4eb5e6d258c8239e941441b22bdad2ba1b1c7/handoff/chatgpt-m19-rp023-close-preparation-20261202/Report.md)

## 3. 格納する原本と効力

表の左欄はすべて `cd441e1c24d79ebd0ea9eb718081bf201deeed68:handoff/chatgpt-baseline-consolidation-20261130/` からの相対パス。右欄は候補 `main:engine/baselines/f-sq-n3-20261130/` からの相対パス。固定原本11件はpayload `70df579e832833831463ed4e3a30c807f2fb7f2b` とも一致。12件目の `Custody.json` は最終固定版で追加された履歴証拠。

| 元ファイル | 区分・用途 | 格納先相対パス |
| --- | --- | --- |
| Run.py | 採用。11段起動、固定原本展開、段間の一致済み原票を接続 | Run.py |
| GitRead.py | 採用。固定Git読取、照合済み再生成バイトの受け渡し | GitRead.py |
| Stages.json | 採用。順序、元ランナー・checkoutの固定点 | Stages.json |
| requirements.txt | 採用。openpyxl==3.1.5 | requirements.txt |
| README.md | 運用版を採用。変数・移設パス・固定履歴取得を訂正。原本は証拠としてそのまま保存 | README.md（訂正版）、evidence/README.md（原本） |
| Dependencies.json | 証拠。固定339件のパス・ハッシュ・利用経路 | evidence/Dependencies.json |
| Validation.json | 証拠。既存11段・121件一致と段別経路 | evidence/Validation.json |
| Manifest.json | 証拠。元配置、元ハッシュ、抽出仕様、過去の状態表記 | evidence/Manifest.json |
| Custody.json | 証拠。元payload保全。移設後の保全レシートとは別 | evidence/Custody.json |
| Report.md | 証拠。既存実行・解釈範囲 | evidence/Report.md |
| References.md | 証拠。統合比較・検算・表示の固定参照 | evidence/References.md |
| Replayed_Main_Annual.csv | 結果スナップショット。一般政府・主系列270行。実行時入力には使わない | evidence/Replayed_Main_Annual.csv |

`evidence/` 内の相対リンクは原本同士を同じ階層に保存して維持する。証拠原本のManifest・Custodyにある元パスやNON_CANONICAL表記は取得時の来歴。運用版READMEに新しい適用範囲、原本の固定元と移設マッピングを記す。上流入力・23比較出力・検算成果は付録および元固定版を参照し、運用ディレクトリへの複製は不要。

[主対象固定ツリー](https://github.com/spe-flatvat/SPE/tree/cd441e1c24d79ebd0ea9eb718081bf201deeed68/handoff/chatgpt-baseline-consolidation-20261130)

## 4. 実行依存とHOLD分離

各段の元パス接頭辞は `handoff/chatgpt-`。Run.pyは各段の固定ディレクトリから全 `.py` と、存在するトップレベル `Config.json` を展開する。householdは固定Runtime_Sources.jsonも解釈し、4段の家計ランナーとネイティブ実装・入力を解決する。トレースには直接worktreeを読む処理の全ファイルが列挙されるとは限らないため、実行には4つの固定tree全体を元Gitから取得する。ソースの `--root` はディレクトリを移した新しいmainの最新版を各段に渡す設定ではない。

| 段 | 元フォルダ末尾 | 固定コミット | worktree |
| --- | --- | --- | --- |
| indicators | `f-sq-n3-common-indicators-20261123` | `8a8edb403b960cceb535f9b70461646e9374c229` | 共通 |
| household | `f-middle-class-integrated-20261123` | `89e5ee2eead0f1b846d33ed0c315168fc461ceb9` | 共通 |
| prices | `common-price-nominal-real-20261125` | `2d8cb85878c931d9d127755af6d2eb336c04c04d` | 共通 |
| f_latest | `f-latest-integration-20261125` | `3d3507e2df9218a6bbda587e9b8b0c0d423ae2ac` | 共通 |
| dynamics | `common-risk-dynamic-20261125` | `586cceb2a86c66265237a3616b92dc78f506c786` | `6ffd83bb2ce4944ea59690b63e93aca1f6826c40` |
| redemption | `n3-redemption-allocation-20261125` | `08d9bddce5bf310e7caf107f70ddf363c341dfa7` | `1ecb4399ae81bdcddd95f3a4c7f88ec8366fafca` |
| fiscal_base | `sq-common-fiscal-20261126` | `a6387536959966f1e5a027286065fcb9355439e5` | `25af48f0c697d06bf5243e497b3a44d2b69d6a08` |
| sq_fiscal | `sq-fiscal-completion-20261126` | `f6861604ce1107a42247b6407b877f704798c744` | 共通 |
| f_fiscal | `f-common-fiscal-20261129` | `1239343bd128b60ecdb3ed646df88c48b739363f` | 共通 |
| n3_fiscal | `n3-common-fiscal-20261129` | `0e815dbe6d3731124f07249b6a02ae9a76b9ca8c` | 共通 |
| comparison | `common-economic-fiscal-comparison-20261129` | `235d6e78e4c57d5335a26d8abe0da9429b3462a8` | 共通 |

共通worktreeは `235d6e78e4c57d5335a26d8abe0da9429b3462a8`。共通、dynamics、redemption、fiscal_baseのtree SHAは順に `80c34b1dfa3b1d6ef62226a410c0ac4fc9add9cf`、`46eeb725ca41d3b60284ecc921136ec82df9a266`、`4fa6a6ccc55fb1b28b495f9a7d9dbc817055d855`、`910fba4d16829f2fba2bac25f1a30fc73c6d51d8`。今回、4つとも新規環境でcheckoutを確認した。

- **推移コードと入力。** worktreeから直接読み込む例は `handoff/chatgpt-sq-baseline-contract-three-scenario-recalculation-20261123/Three_Scenario_Worker.py`、`handoff/chatgpt-n3-gdp-gap-causal-attribution-20261123/Attribution_Runtime.py`、`handoff/chatgpt-n3-f-parity-implementation-20261122/Macro_Adapter.py`、`handoff/chatgpt-n3-policy-burden-diagnosis-20261122/N3_Policy_Burden_Diagnosis_Reproduce.py`、`handoff/f-household-social-20261120/Model.py`、`handoff/chatgpt-f-income-calibration-20261123/calibration-evidence/{Inputs.json,Run.py,Wage_Shares.csv}`。dynamicsのRuntimeがこれらを実行・読取する。さらに財政側は `handoff/chatgpt-common-risk-dynamic-20261125/{Run.py,Runtime.py}`、`handoff/chatgpt-n3-redemption-allocation-20261125/Allocation.py`、`handoff/chatgpt-sq-common-fiscal-20261126/Runtime.py` を使用し、固定版との一致を確認する。表のworktreeで元相対パスを保持する。
- **政策・統計。** 固定Git読取339件のトップ階層はhandoff 308、policies 18、specifications 10、engine 3。legacyのM8ランナー・prototype、SimulationSpecification v6／Annex、F／SQ／N3政策原本・付属文書を固定参照する。国民経済計算GFS、部門勘定・ストック、内閣府試算のxlsxは `747273674daed0d648c58aa8fdc07ebe203e6046:handoff/chatgpt-national-fiscal-closure-20261121/`。付録に各ファイルを列挙。上流入力・比較用原票・検算照合原本も固定ロードされる。M18の既存評価規範を置き換える運用は対象外。ここでのPB・条件付き債務は別の開発比較出力として取り扱う。
- **履歴外2件。** `3c77eafc2073fdaba4c129164817d2f57c9421b9` のN3医療DRAFTは実際に使う入力コード。F／SQ／N3固定シナリオを再現するための参照を維持し、コードや政策本文自体の正式採用からは除外する。これを外す構成では現行121件一致を引き継げない。`da79ab621de27a1a2df8dd3edf050e4f02fac63a` の検算・保全JSONもランナーが読むため取得必須。両者は現時点で `work/claude-handoff`（先端 `b1ef97216018c737e7675a9dced5b474ea457504`）から到達する。残り39件は基準の主履歴から到達する。main単独cloneでは共通worktreeのコミットを解決できない。
- **HOLD境界。** 339件と11段の展開コードにM19/RP-023候補やレビュー資料への読取参照は見つからなかった。別worktreeに同居するレビュー文書はcheckoutされ得るが、実行入力に指定されていない。元のHOLD対象資産をmainへ取り込むための履歴mergeは選ばず、§3で指定したファイルだけを抽出する。固定リポジトリ全体へのアクセスが必要なことと、どの資産を正式採用するかは区別する。

## 5. 既存PASSと採用時の表示境界

| 根拠 | 再利用する成果と制約 |
| --- | --- |
| 11月30日基準 `cd441e1`、Run・Validation・Custody | Linux、Python 3.12.14、openpyxl 3.1.5。11段PASS_BYTE_MATCH、121/121、payload 11原本の保全。基準入口で上流計算から比較の生成へ接続。Aの共通リスク90ケース年次は固定原票を使用。Aを含む財政計算にも固定アンカー・政策原票が残る。 |
| 11月29日統合比較 `235d6e78` と独立検算 `120e8232` | 2026〜2055、A・C/P2・D/P2。基本270、共通財政感度1080、固有財政感度120、計1470ケース年次。4勘定範囲で5880行。732項目（722 PASS、10 INFO、FAIL 0）、PASS_WITH_LIMITATIONS。統合段は結合・派生計算、上流段で経済・財政を再計算。 |
| D1〜D6（独立検算のDiscrepancies.md） | その他収入再分類、比較不能な感度資産表示、N3主系列とR100_I分岐、必要改善額ゼロ下限、累積フロー限定、年齢構造等の独立再構築範囲。現固定版へ補正を適用した実績ではない。 |
| V1/V2（`f864780f` HTML独立検算） | N3主系列／R100_I感度の説明混在、統合比較検算・HTML検算・自己確認の範囲表示。表示参考。HTML・PDFおよび監査素材は実行対象から除外。 |
| X1/X2（`b1ef972` Colab検算） | X1はHTMLのDRAFT・非採用・全国推計未検証注記欠落。X2は既存Linux Validationの再掲でColab固有証跡が不足。CSV3件・HTMLの数値・表示はPASS_WITH_LIMITATIONS、固定参照側121件一致。Colab固有実行と再生成原本、推計妥当性はNOT_VERIFIED。Colab成果 `d771c574` は参考。 |

条件付き債務・調達は条件付き推計。実際の発行額・現金不足を示すものではない。N3課税基盤の全国校正、家計購買力の横断比較、その他未実装・比較不能項目は元の留保を保持。共通財政推計・R100_I等の非採用枝と政策固有感度を主系列から区別する。採用の効力は開発用再現基準に限定し、政策決定、推計の外部妥当性、公開承認、損税解消を含む第二期必達目標の全面達成は別途判断する。

[統合比較・一次資料](https://github.com/spe-flatvat/SPE/commit/235d6e78e4c57d5335a26d8abe0da9429b3462a8) · [独立検算](https://github.com/spe-flatvat/SPE/commit/120e823254818624f2813f6be983af12e5d84f88) · [HTML検算](https://github.com/spe-flatvat/SPE/commit/f864780f7ba49f56f62f68adb8428de9188ae8c9) · [Colab成果](https://github.com/spe-flatvat/SPE/commit/d771c5749234010cf9a4da13d4fa2d1945fc7eb0) · [Colab検算](https://github.com/spe-flatvat/SPE/commit/b1ef97216018c737e7675a9dced5b474ea457504)

## 6. Owner裁定と承認後の作業

Ownerの判断は、**①12原本＋運用READMEを固定開発基準として採用する範囲、②格納branch・パスと必要なら正式M番号、③主履歴と履歴外2件を到達可能な参照で保持する扱い**。正式効力・記録は現行Workflowに従う。現在の公開リモートからの取得は確認できたが、参照の削除や履歴書換え後のSHA単独取得は保証できない。推奨は `work/chatgpt-handoff` の固定基準を含む履歴と、`work/claude-handoff` の2件を含む履歴を維持すること。既存refを維持できない場合のみ、Owner指定の保持refで両系統を到達可能にしてから採用する。別リポジトリや配布物への履歴全体コピーは不要。

1. 承認対象のbranch・パスで競合と現行差分を確認。固定commitのblobから§3の明細どおりに抽出し、原本を既存ハッシュに照合。新規運用READMEだけを編集する。旧READMEの `baseline=` と `$d` の不一致を一変数へ統一し、固定採用版のcheckout、依存取得、外部の未作成出力先、証拠原本の位置を記載する。
2. 採用先チェックアウトで、下記の取得・実行手順を用意する。`ADOPTED_COMMIT` は承認後の新固定SHA、`d` はOwnerが選んだ採用先パス。Python 3.10以上とGit、Linux互換シェル、worktree作成可能なローカル領域が必要。検算・表示参照の追加fetchは実行コマンドから外す。

```sh
git checkout --detach "$ADOPTED_COMMIT"
git fetch --no-tags origin refs/heads/work/chatgpt-handoff
git fetch --no-tags origin \
  3c77eafc2073fdaba4c129164817d2f57c9421b9 \
  da79ab621de27a1a2df8dd3edf050e4f02fac63a
d=engine/baselines/f-sq-n3-20261130
python -m pip install -r "$d/requirements.txt"
python -B "$d/Run.py" --root . --outdir ../spe-baseline-output
```

3. 格納前の限定確認として、採用差分が合意範囲に収まること、READMEの3参照ファイルと出力先の解決、4 worktree、339 blob、入口の起動を確認する。移設時は同じ運用パスから `Baseline` の初期化で隣接GitRead.pyの読み込みとshim生成、Stages.jsonの読取まで確認する。各段の固定ソース・入力・環境を変更した場合に限り影響段を追加確認する。既存121件一致を採用ゲートとして全面再計算する必要はない。上の実行コマンドは利用時の全段実行用。
4. 既存承認条件に基づき指定先に固定した後、新規取得した承認先branchの固定commitから全格納ファイルを再取得し、提出原本・訂正版READMEの対応する実バイトとサイズ・SHA-256を比較する。固定commit、格納パス、取得経路、照合状態を報告する。履歴外2件も新規取得経路で解決できることを確認する。

## 7. 調査の確認範囲

固定依頼書 `afd293b1cd2a321a7091c868c2f8ca360bdd7d7f` と前回報告書を確認。今回の新規Git取得は `work/chatgpt-handoff` の履歴と履歴外2 SHA。payload 11件、固定入力339件のSHA-256・サイズ、4 checkout、移設入口 `--help` と初期化・設定読取を直接確認した。新規に計算を行ったのはハッシュ等の確認のみで、モデル・Colabは未実行。残る決定は§6のOwner裁定。将来のref保全方針とmainへの実際の格納は現時点では未確定。

## 付録　固定依存の実ファイル一覧

各小見出しが固定Commit、その直下の行がリポジトリ相対パス。採用先はいずれも元Gitの同一 `commit:path`（参照のみ、移設先に複製しない）。用途は末尾の記号で示す。F＝固定読取、M＝展開、O＝出力照合、R＝上流再生成バイトの受領経路、I＝実行時依存索引。Oのみのファイルも既存Run.pyの照合で必要。利用段、各サイズ・SHA-256は同一固定版の `Dependencies.json` を参照。直接checkoutの推移参照は§4の4 treeで固定する。

### `00f2a32d30af57f96f6080cf52a3420c743353d5` (1件)

```text
F handoff/chatgpt-f-middle-class-integrated-request-20261123/SPE_Work_F_Middle_Class_Integrated_Incidence_Execution_Request_20261123.md
```

### `01fd26973ff41797d424b51ec9894e279316d1b5` (14件)

```text
F engine/m8_scenario_runner.py
F engine/prototype.py
F handoff/chatgpt-common-price-nominal-real-request-20261125/SPE_Work_Common_Price_Nominal_Real_Connection_Request_20261125.md
F handoff/chatgpt-f-middle-class-integrated-20261123/stage3-purchasing-power/Run.py
F handoff/chatgpt-statusquo-common-macro-limited-diagnostic-20261123/SQ_Common_Runtime.py
F handoff/f-household-social-20261120/Model.py
F handoff/f-tx01-tx03-20261118/SPE_F_TX_Model_DRAFT_20261118.py
F handoff/f-vat-core-20261120/Model.py
F policies/FreedomPolicies.md
F policies/FreedomPolicies_Annex.md
F policies/New3linesPolicies.md
F policies/StatusQuo.md
F specifications/SimulationSpecification_v6.md
F specifications/SimulationSpecification_v6_Annex.md
```

### `020de3d5f2f9568139734e78a9535e1f5993147e` (26件)

```text
FM handoff/chatgpt-f-2035-education-trigger-sensitivity-20261123/sources/Prior_Worker.py
FM handoff/chatgpt-f-2035-education-trigger-sensitivity-20261123/sources/handoff/chatgpt-f-policy-cohort-fte-20261123/ANNUAL_FINE_WEEK_HOURS/Annual_Comparison_2026_2055.csv
FM handoff/chatgpt-f-2035-education-trigger-sensitivity-20261123/sources/handoff/chatgpt-f-policy-cohort-fte-20261123/ANNUAL_FINE_WEEK_HOURS/Connection_Inputs.json
FM handoff/chatgpt-f-2035-education-trigger-sensitivity-20261123/sources/handoff/chatgpt-n3-transition-financing-full-dynamics-20261122/Medical_Initialization.json
FM handoff/chatgpt-f-2035-education-trigger-sensitivity-20261123/sources/handoff/f-common-endoflife-finalization-20261121/CommonEndOfLife.py
FM handoff/chatgpt-f-2035-education-trigger-sensitivity-20261123/sources/handoff/f-common-endoflife-finalization-20261121/CommonInterface.py
FM handoff/chatgpt-f-2035-education-trigger-sensitivity-20261123/sources/handoff/f-common-endoflife-finalization-20261121/Demand.py
FM handoff/chatgpt-f-2035-education-trigger-sensitivity-20261123/sources/handoff/f-common-endoflife-finalization-20261121/FMedical.py
FM handoff/chatgpt-f-2035-education-trigger-sensitivity-20261123/sources/handoff/f-common-endoflife-finalization-20261121/Inputs.json
FM handoff/chatgpt-f-2035-education-trigger-sensitivity-20261123/sources/handoff/f-common-endoflife-finalization-20261121/Model.py
FM handoff/chatgpt-f-2035-education-trigger-sensitivity-20261123/sources/handoff/f-education-20261121/Annual.csv
FM handoff/chatgpt-f-2035-education-trigger-sensitivity-20261123/sources/handoff/f-education-20261121/Inputs.json
FM handoff/chatgpt-f-2035-education-trigger-sensitivity-20261123/sources/handoff/f-education-20261121/Model.py
FM handoff/chatgpt-f-2035-education-trigger-sensitivity-20261123/sources/handoff/f-household-social-20261120/Inputs.json
FM handoff/chatgpt-f-2035-education-trigger-sensitivity-20261123/sources/handoff/f-integrated-20261121/Annual.csv
FM handoff/chatgpt-f-2035-education-trigger-sensitivity-20261123/sources/handoff/f-integrated-20261121/Inputs.json
FM handoff/chatgpt-f-2035-education-trigger-sensitivity-20261123/sources/handoff/f-integrated-20261121/Model.py
FM handoff/chatgpt-f-2035-education-trigger-sensitivity-20261123/sources/handoff/f-medical-common-20261121/Annual.csv
FM handoff/chatgpt-f-2035-education-trigger-sensitivity-20261123/sources/handoff/f-medical-common-20261121/Common_EndOfLife.csv
FM handoff/chatgpt-f-2035-education-trigger-sensitivity-20261123/sources/handoff/f-medical-common-20261121/Medical_Accounts.csv
FM handoff/chatgpt-f-2035-education-trigger-sensitivity-20261123/sources/handoff/f-pension-policy-20261120/Inputs.json
FM handoff/chatgpt-f-2035-education-trigger-sensitivity-20261123/sources/handoff/f-vat-core-20261120/Annual.csv
FM handoff/chatgpt-f-2035-education-trigger-sensitivity-20261123/sources/handoff/f-vat-core-20261120/Inputs.json
FM handoff/chatgpt-f-2035-education-trigger-sensitivity-20261123/sources/handoff/f-vat-core-20261120/Model.py
FM handoff/chatgpt-f-2035-education-trigger-sensitivity-20261123/sources/policies/FreedomPolicies.md
FM handoff/chatgpt-f-2035-education-trigger-sensitivity-20261123/sources/policies/FreedomPolicies_Annex.md
```

### `08d9bddce5bf310e7caf107f70ddf363c341dfa7` (13件)

```text
FM handoff/chatgpt-n3-redemption-allocation-20261125/Allocation.py
OR handoff/chatgpt-n3-redemption-allocation-20261125/Allocation_Bridge.csv
OR handoff/chatgpt-n3-redemption-allocation-20261125/Annual.csv
F handoff/chatgpt-n3-redemption-allocation-20261125/Authority_Status.csv
F handoff/chatgpt-n3-redemption-allocation-20261125/Custody.json
OR handoff/chatgpt-n3-redemption-allocation-20261125/Dependencies.json
OR handoff/chatgpt-n3-redemption-allocation-20261125/Fiscal_Residual.csv
OR handoff/chatgpt-n3-redemption-allocation-20261125/Key_Years.csv
F handoff/chatgpt-n3-redemption-allocation-20261125/Manifest.json
F handoff/chatgpt-n3-redemption-allocation-20261125/Report.md
FM handoff/chatgpt-n3-redemption-allocation-20261125/Run.py
OR handoff/chatgpt-n3-redemption-allocation-20261125/Scenario_Comparison.csv
OR handoff/chatgpt-n3-redemption-allocation-20261125/Validation.json
```

### `0e815dbe6d3731124f07249b6a02ae9a76b9ca8c` (19件)

```text
OR handoff/chatgpt-n3-common-fiscal-20261129/Annual.csv
OR handoff/chatgpt-n3-common-fiscal-20261129/Authority_Annual.csv
O handoff/chatgpt-n3-common-fiscal-20261129/Authority_Status.csv
O handoff/chatgpt-n3-common-fiscal-20261129/Connection_Status.csv
O handoff/chatgpt-n3-common-fiscal-20261129/Consolidation.csv
O handoff/chatgpt-n3-common-fiscal-20261129/Control.csv
O handoff/chatgpt-n3-common-fiscal-20261129/Dependencies.json
OR handoff/chatgpt-n3-common-fiscal-20261129/Fiscal_Bridge.csv
OR handoff/chatgpt-n3-common-fiscal-20261129/Fiscal_Residual.csv
M handoff/chatgpt-n3-common-fiscal-20261129/Inputs.py
O handoff/chatgpt-n3-common-fiscal-20261129/Key_Years.csv
F handoff/chatgpt-n3-common-fiscal-20261129/Manifest.json
OR handoff/chatgpt-n3-common-fiscal-20261129/Original_Reference.csv
M handoff/chatgpt-n3-common-fiscal-20261129/Policy.py
OR handoff/chatgpt-n3-common-fiscal-20261129/Policy_Flow_Mapping.csv
M handoff/chatgpt-n3-common-fiscal-20261129/Run.py
OR handoff/chatgpt-n3-common-fiscal-20261129/Sensitivity.csv
O handoff/chatgpt-n3-common-fiscal-20261129/Stock_Flow_Bridge.csv
OR handoff/chatgpt-n3-common-fiscal-20261129/Validation.json
```

### `1239343bd128b60ecdb3ed646df88c48b739363f` (18件)

```text
OR handoff/chatgpt-f-common-fiscal-20261129/Annual.csv
OR handoff/chatgpt-f-common-fiscal-20261129/Connection_Status.csv
OR handoff/chatgpt-f-common-fiscal-20261129/Consolidation.csv
OR handoff/chatgpt-f-common-fiscal-20261129/Control.csv
F handoff/chatgpt-f-common-fiscal-20261129/Custody.json
OR handoff/chatgpt-f-common-fiscal-20261129/Dependencies.json
OR handoff/chatgpt-f-common-fiscal-20261129/Fiscal_Bridge.csv
OR handoff/chatgpt-f-common-fiscal-20261129/Fiscal_Residual.csv
OR handoff/chatgpt-f-common-fiscal-20261129/Key_Years.csv
F handoff/chatgpt-f-common-fiscal-20261129/Manifest.json
OR handoff/chatgpt-f-common-fiscal-20261129/Original_Reference.csv
FM handoff/chatgpt-f-common-fiscal-20261129/Policy.py
OR handoff/chatgpt-f-common-fiscal-20261129/Policy_Flow_Mapping.csv
F handoff/chatgpt-f-common-fiscal-20261129/Report.md
FM handoff/chatgpt-f-common-fiscal-20261129/Run.py
OR handoff/chatgpt-f-common-fiscal-20261129/Sensitivity.csv
OR handoff/chatgpt-f-common-fiscal-20261129/Stock_Flow_Bridge.csv
OR handoff/chatgpt-f-common-fiscal-20261129/Validation.json
```

### `149bbf03675884cb8f3fcea96689ebc9e975fac7` (2件)

```text
F handoff/chatgpt-statusquo-common-macro-limited-diagnostic-20261123/Common_Trace_BASE_REPLAY.json
F handoff/chatgpt-statusquo-common-macro-limited-diagnostic-20261123/SQ_Baseline_Variant_Provenance_And_Comparability.csv
```

### `14e1ff956e30469936487917e106b574cb296447` (4件)

```text
F handoff/chatgpt-f-common-fiscal-request-20261129/SPE_Work_F_Common_Fiscal_Integration_Request_20261129.md
F policies/FreedomPolicies.md
F policies/FreedomPolicies_Annex.md
F specifications/SimulationSpecification_v6_Annex.md
```

### `1ecb4399ae81bdcddd95f3a4c7f88ec8366fafca` (13件)

```text
F handoff/chatgpt-n3-assumptions-specification-calibration-separation-20261123/Sensitivity_Runtime.py
F handoff/chatgpt-n3-central-local-funding-accounts-20261122/N3_Central_Local_Cash_Asset_Inventory.csv
F handoff/chatgpt-n3-central-local-funding-accounts-20261122/N3_Central_Local_Official_Account_Map.csv
F handoff/chatgpt-n3-financing-authority-feasibility-20261123/N3_Central_Local_Financing_Legal_Authority_Map.csv
F handoff/chatgpt-n3-financing-authority-feasibility-20261123/N3_GI_Expenditure_Financing_Eligibility.csv
F handoff/chatgpt-n3-gdp-gap-causal-attribution-20261123/Attribution_Runtime.py
F handoff/chatgpt-n3-native-vs-diagnostic-separation-20261123/Resolved_Separation_Runtime.py.txt
F handoff/chatgpt-n3-policy-gi-executor-financing-mapping-20261123/Conditional_Executor_Routing_Inputs.json
F handoff/chatgpt-n3-policy-gi-executor-financing-mapping-20261123/N3_GI_Executor_Financing_Eligibility_Map.csv
F handoff/chatgpt-n3-redemption-allocation-request-20261125/SPE_Work_N3_Redemption_Allocation_Sensitivity_Request_20261125.md
F handoff/chatgpt-national-fiscal-closure-20261121/National_Fiscal.py
F policies/New3linesPolicies.md
F specifications/SimulationSpecification_v6.md
```

### `235d6e78e4c57d5335a26d8abe0da9429b3462a8` (25件)

```text
O handoff/chatgpt-common-economic-fiscal-comparison-20261129/Annual_Comparison.csv
O handoff/chatgpt-common-economic-fiscal-comparison-20261129/Comparability.csv
M handoff/chatgpt-common-economic-fiscal-comparison-20261129/Config.json
O handoff/chatgpt-common-economic-fiscal-comparison-20261129/Cumulative_Comparison.csv
O handoff/chatgpt-common-economic-fiscal-comparison-20261129/Dependencies.json
O handoff/chatgpt-common-economic-fiscal-comparison-20261129/F_Synthetic_Households.csv
O handoff/chatgpt-common-economic-fiscal-comparison-20261129/Fiscal_Decomposition.csv
O handoff/chatgpt-common-economic-fiscal-comparison-20261129/Fiscal_Decomposition_Cumulative.csv
O handoff/chatgpt-common-economic-fiscal-comparison-20261129/Household_Social_Comparison.csv
O handoff/chatgpt-common-economic-fiscal-comparison-20261129/Improvement_Cumulative.csv
O handoff/chatgpt-common-economic-fiscal-comparison-20261129/Improvement_Diagnostics.csv
O handoff/chatgpt-common-economic-fiscal-comparison-20261129/Key_Years.csv
O handoff/chatgpt-common-economic-fiscal-comparison-20261129/N3_Authority.csv
O handoff/chatgpt-common-economic-fiscal-comparison-20261129/N3_Pension_Partial.csv
O handoff/chatgpt-common-economic-fiscal-comparison-20261129/N3_Tax_Calibration.csv
O handoff/chatgpt-common-economic-fiscal-comparison-20261129/Original_Reference.csv
O handoff/chatgpt-common-economic-fiscal-comparison-20261129/Policy_Flows.csv
O handoff/chatgpt-common-economic-fiscal-comparison-20261129/Policy_Flows_Cumulative.csv
O handoff/chatgpt-common-economic-fiscal-comparison-20261129/Policy_Sensitivity.csv
O handoff/chatgpt-common-economic-fiscal-comparison-20261129/Policy_Sensitivity_Summary.csv
O handoff/chatgpt-common-economic-fiscal-comparison-20261129/Reused_Validation.csv
M handoff/chatgpt-common-economic-fiscal-comparison-20261129/Run.py
O handoff/chatgpt-common-economic-fiscal-comparison-20261129/Sensitivity_Comparison.csv
O handoff/chatgpt-common-economic-fiscal-comparison-20261129/Sensitivity_Robustness.csv
O handoff/chatgpt-common-economic-fiscal-comparison-20261129/Validation.json
```

### `248cd3ace9ddcb771e9a766363ad8a2349a48fb9` (8件)

```text
F engine/m8_scenario_runner.py
F handoff/chatgpt-f-latest-integration-request-20261125/SPE_Work_F_Latest_Implementation_Integration_Request_20261125.md
F handoff/chatgpt-f-policy-coverage-completion-20261123/Coverage.md
F handoff/f-household-social-20261120/Model.py
F handoff/f-vat-core-20261120/Model.py
F policies/FreedomPolicies.md
F policies/FreedomPolicies_Annex.md
F specifications/SimulationSpecification_v6.md
```

### `25af48f0c697d06bf5243e497b3a44d2b69d6a08` (3件)

```text
F policies/StatusQuo.md
F specifications/SimulationSpecification_v6.md
F specifications/SimulationSpecification_v6_Annex.md
```

### `2d8cb85878c931d9d127755af6d2eb336c04c04d` (10件)

```text
OR handoff/chatgpt-common-price-nominal-real-20261125/Annual.csv
F handoff/chatgpt-common-price-nominal-real-20261125/Custody.json
OR handoff/chatgpt-common-price-nominal-real-20261125/Dependencies.json
O handoff/chatgpt-common-price-nominal-real-20261125/F_Household_Price.csv
O handoff/chatgpt-common-price-nominal-real-20261125/Key_Years.csv
O handoff/chatgpt-common-price-nominal-real-20261125/Policy_Gaps.csv
O handoff/chatgpt-common-price-nominal-real-20261125/Price_Contribution.csv
F handoff/chatgpt-common-price-nominal-real-20261125/Report.md
FM handoff/chatgpt-common-price-nominal-real-20261125/Run.py
O handoff/chatgpt-common-price-nominal-real-20261125/Validation.json
```

### `2e91eb895a0a09fa930a74417465ceebcfb1a4dc` (3件)

```text
FM handoff/chatgpt-f-income-calibration-20261123/calibration-evidence/Inputs.json
FM handoff/chatgpt-f-income-calibration-20261123/calibration-evidence/Run.py
FM handoff/chatgpt-f-income-calibration-20261123/calibration-evidence/Wage_Shares.csv
```

### `2f36fd5e957e62563a2a2809630386a022d9a8cf` (1件)

```text
F handoff/chatgpt-n3-household-tax-path-review-20261123/N3_Household_Tax_Calibration_Gaps.csv
```

### `3c77eafc2073fdaba4c129164817d2f57c9421b9` (1件)

```text
F handoff/claude-n3-model-draft-20261121/SPE_N3_Medical_On_CommonSQ_Draft_DRAFT_20261121.py
```

### `3d3507e2df9218a6bbda587e9b8b0c0d423ae2ac` (11件)

```text
OR handoff/chatgpt-f-latest-integration-20261125/Annual.csv
O handoff/chatgpt-f-latest-integration-20261125/Contributions.csv
F handoff/chatgpt-f-latest-integration-20261125/Custody.json
OR handoff/chatgpt-f-latest-integration-20261125/Dependencies.json
OR handoff/chatgpt-f-latest-integration-20261125/Funding_Residual.csv
F handoff/chatgpt-f-latest-integration-20261125/Inclusion.csv
O handoff/chatgpt-f-latest-integration-20261125/Key_Years.csv
F handoff/chatgpt-f-latest-integration-20261125/Report.md
FM handoff/chatgpt-f-latest-integration-20261125/Run.py
F handoff/chatgpt-f-latest-integration-20261125/Unconnected.csv
O handoff/chatgpt-f-latest-integration-20261125/Validation.json
```

### `4a1990681b13c3806bec713f3ac0c269f5dc9565` (2件)

```text
F policies/StatusQuo.md
F specifications/SimulationSpecification_v6_Annex.md
```

### `586cceb2a86c66265237a3616b92dc78f506c786` (16件)

```text
OR handoff/chatgpt-common-risk-dynamic-20261125/Annual.csv
F handoff/chatgpt-common-risk-dynamic-20261125/Connection_Status.csv
F handoff/chatgpt-common-risk-dynamic-20261125/Custody.json
OR handoff/chatgpt-common-risk-dynamic-20261125/Dependencies.json
OR handoff/chatgpt-common-risk-dynamic-20261125/Dynamic_Bridge.csv
OR handoff/chatgpt-common-risk-dynamic-20261125/F_Household_Sensitivity.csv
OR handoff/chatgpt-common-risk-dynamic-20261125/Fiscal_Residual.csv
OR handoff/chatgpt-common-risk-dynamic-20261125/Key_Years.csv
F handoff/chatgpt-common-risk-dynamic-20261125/Manifest.json
OR handoff/chatgpt-common-risk-dynamic-20261125/Policy_Gaps.csv
OR handoff/chatgpt-common-risk-dynamic-20261125/Recovery_Events.csv
F handoff/chatgpt-common-risk-dynamic-20261125/Report.md
FM handoff/chatgpt-common-risk-dynamic-20261125/Run.py
FM handoff/chatgpt-common-risk-dynamic-20261125/Runtime.py
OR handoff/chatgpt-common-risk-dynamic-20261125/Summary.csv
OR handoff/chatgpt-common-risk-dynamic-20261125/Validation.json
```

### `5f5443d168c9225b33e7d7c85ae6e7d119054f4a` (7件)

```text
FM handoff/chatgpt-f-distribution-fiscal-integration-20261123/stage1-distribution/Common.py
FM handoff/chatgpt-f-distribution-fiscal-integration-20261123/stage1-distribution/Dependencies.json
FM handoff/chatgpt-f-distribution-fiscal-integration-20261123/stage1-distribution/Replay.py
FM handoff/chatgpt-f-hyper-depreciation-retained-earnings-20261123/Runtime_Sources.json
F handoff/chatgpt-f-median-fiscal-residual-20261123/fiscal-residual/Annual.csv
F handoff/chatgpt-f-median-fiscal-residual-20261123/fiscal-residual/Report.md
F handoff/chatgpt-f-median-fiscal-residual-20261123/median-attribution/Annual.csv
```

### `6a9ccc854f7088339d58c9490174cc1463d2a203` (3件)

```text
F handoff/f-common-endoflife-finalization-20261121/Annual.csv
F handoff/f-common-endoflife-finalization-20261121/Inputs.json
F handoff/f-common-endoflife-finalization-20261121/Validation.json
```

### `6ffd83bb2ce4944ea59690b63e93aca1f6826c40` (6件)

```text
F handoff/chatgpt-common-risk-dynamic-request-20261125/SPE_Work_Common_Risk_Dynamic_Integration_Request_20261125.md
F policies/FreedomPolicies.md
F policies/FreedomPolicies_Annex.md
F policies/New3linesPolicies.md
F policies/StatusQuo.md
F specifications/SimulationSpecification_v6.md
```

### `747273674daed0d648c58aa8fdc07ebe203e6046` (10件)

```text
F handoff/chatgpt-national-fiscal-closure-20261121/CAO_202607_Projections.xlsx
F handoff/chatgpt-national-fiscal-closure-20261121/Checks.json
F handoff/chatgpt-national-fiscal-closure-20261121/MOF_Anchor_References.csv
F handoff/chatgpt-national-fiscal-closure-20261121/Official_Fiscal_Baseline_2025_2040.csv
F handoff/chatgpt-national-fiscal-closure-20261121/SNA2024_GFS.xlsx
F handoff/chatgpt-national-fiscal-closure-20261121/SNA2024_Sector_Accounts.xlsx
F handoff/chatgpt-national-fiscal-closure-20261121/SNA2024_Sector_Snapshot.csv
F handoff/chatgpt-national-fiscal-closure-20261121/SNA2024_Sector_Stocks.xlsx
F handoff/chatgpt-national-fiscal-closure-20261121/Statistical_Cell_Map.csv
F handoff/chatgpt-national-fiscal-closure-20261121/Statistical_Source_Receipts.json
```

### `7dd893eeed781af2bb323c424b456fdd907a667f` (14件)

```text
F handoff/chatgpt-sq-baseline-contract-three-scenario-recalculation-20261123/BASE_REPLAY/Common_Trace_BASE_REPLAY.json
F handoff/chatgpt-sq-baseline-contract-three-scenario-recalculation-20261123/F/F_Actual_Annual.json
F handoff/chatgpt-sq-baseline-contract-three-scenario-recalculation-20261123/F/F_Medical_Reference_Inputs.json
F handoff/chatgpt-sq-baseline-contract-three-scenario-recalculation-20261123/F/F_Runtime_Trace.json
F handoff/chatgpt-sq-baseline-contract-three-scenario-recalculation-20261123/F_OLD/F_Actual_Annual.json
F handoff/chatgpt-sq-baseline-contract-three-scenario-recalculation-20261123/N3/N3_Actual_Annual.json
F handoff/chatgpt-sq-baseline-contract-three-scenario-recalculation-20261123/N3/N3_Actual_Fiscal.json
F handoff/chatgpt-sq-baseline-contract-three-scenario-recalculation-20261123/N3/N3_Common_Input_Contract.json
F handoff/chatgpt-sq-baseline-contract-three-scenario-recalculation-20261123/N3/N3_Runtime_Midpoints.json
F handoff/chatgpt-sq-baseline-contract-three-scenario-recalculation-20261123/N3/N3_SQ_Denominator_States.json
F handoff/chatgpt-sq-baseline-contract-three-scenario-recalculation-20261123/SPE_Three_Scenario_Annual_Comparison_2026_2055.csv
F handoff/chatgpt-sq-baseline-contract-three-scenario-recalculation-20261123/SQ_Baseline_2026_2055.csv
F handoff/chatgpt-sq-baseline-contract-three-scenario-recalculation-20261123/Three_Scenario_Worker.py
F handoff/chatgpt-sq-baseline-contract-three-scenario-recalculation-20261123/Verification.json
```

### `8659df8c70e3d107941dca768a18a250674554e2` (2件)

```text
F policies/FreedomPolicies.md
F policies/FreedomPolicies_Annex.md
```

### `885c108000d765dfc755d2acf5a9ec406c879e24` (13件)

```text
F handoff/chatgpt-n3-assumptions-specification-calibration-separation-20261123/Sensitivity_Runtime.py
F handoff/chatgpt-n3-central-local-funding-accounts-20261122/N3_Central_Local_Cash_Asset_Inventory.csv
F handoff/chatgpt-n3-central-local-funding-accounts-20261122/N3_Central_Local_Official_Account_Map.csv
F handoff/chatgpt-n3-central-local-funding-accounts-20261122/Transfer_Consolidation_Algebra.csv
F handoff/chatgpt-n3-common-fiscal-request-20261129/SPE_Work_N3_Common_Fiscal_Integration_Request_20261129.md
F handoff/chatgpt-n3-financing-authority-feasibility-20261123/N3_Central_Local_Financing_Legal_Authority_Map.csv
F handoff/chatgpt-n3-gdp-gap-causal-attribution-20261123/Attribution_Runtime.py
F handoff/chatgpt-n3-household-tax-path-review-20261123/N3_Household_Tax_Reproduce.py
F handoff/chatgpt-n3-native-vs-diagnostic-separation-20261123/Resolved_Separation_Runtime.py.txt
F handoff/chatgpt-n3-pension-path-review-20261123/N3_Pension_Household_Government_Fund_Annual_Ledger.csv
F handoff/chatgpt-n3-policy-gi-executor-financing-mapping-20261123/N3_GI_Executor_Financing_Eligibility_Map.csv
F policies/New3linesPolicies.md
F specifications/SimulationSpecification_v6_Annex.md
```

### `893a66dd4e10f6dbf7aee183b363e4073ad2e0d0` (4件)

```text
FM handoff/chatgpt-f-income-calibration-20261123/implementation/Annual.csv
F handoff/chatgpt-f-income-calibration-20261123/implementation/Report.md
FM handoff/chatgpt-f-income-calibration-20261123/implementation/Run.py
FM handoff/chatgpt-f-income-calibration-20261123/implementation/Validation.json
```

### `89e5ee2eead0f1b846d33ed0c315168fc461ceb9` (21件)

```text
OR handoff/chatgpt-f-middle-class-integrated-20261123/stage1-benefits-burdens/Annual.csv
OR handoff/chatgpt-f-middle-class-integrated-20261123/stage1-benefits-burdens/Cells.csv
FI handoff/chatgpt-f-middle-class-integrated-20261123/stage1-benefits-burdens/Dependencies.json
F handoff/chatgpt-f-middle-class-integrated-20261123/stage1-benefits-burdens/Report.md
FM handoff/chatgpt-f-middle-class-integrated-20261123/stage1-benefits-burdens/Run.py
OR handoff/chatgpt-f-middle-class-integrated-20261123/stage1-benefits-burdens/Validation.json
O handoff/chatgpt-f-middle-class-integrated-20261123/stage2-income-incidence/Annual.csv
O handoff/chatgpt-f-middle-class-integrated-20261123/stage2-income-incidence/Groups.csv
F handoff/chatgpt-f-middle-class-integrated-20261123/stage2-income-incidence/Report.md
FM handoff/chatgpt-f-middle-class-integrated-20261123/stage2-income-incidence/Run.py
OR handoff/chatgpt-f-middle-class-integrated-20261123/stage2-income-incidence/Validation.json
OR handoff/chatgpt-f-middle-class-integrated-20261123/stage3-purchasing-power/Annual.csv
OR handoff/chatgpt-f-middle-class-integrated-20261123/stage3-purchasing-power/Groups.csv
F handoff/chatgpt-f-middle-class-integrated-20261123/stage3-purchasing-power/Report.md
FM handoff/chatgpt-f-middle-class-integrated-20261123/stage3-purchasing-power/Run.py
OR handoff/chatgpt-f-middle-class-integrated-20261123/stage3-purchasing-power/Validation.json
FOR handoff/chatgpt-f-middle-class-integrated-20261123/stage4-integrated/Comparison.csv
F handoff/chatgpt-f-middle-class-integrated-20261123/stage4-integrated/Custody.json
F handoff/chatgpt-f-middle-class-integrated-20261123/stage4-integrated/Report.md
FM handoff/chatgpt-f-middle-class-integrated-20261123/stage4-integrated/Run.py
FOR handoff/chatgpt-f-middle-class-integrated-20261123/stage4-integrated/Validation.json
```

### `8a8edb403b960cceb535f9b70461646e9374c229` (10件)

```text
OR handoff/chatgpt-f-sq-n3-common-indicators-20261123/Annual_Comparison.csv
OR handoff/chatgpt-f-sq-n3-common-indicators-20261123/Comparison_Contract.csv
F handoff/chatgpt-f-sq-n3-common-indicators-20261123/Custody.json
OR handoff/chatgpt-f-sq-n3-common-indicators-20261123/Dependencies.json
O handoff/chatgpt-f-sq-n3-common-indicators-20261123/F_Household_Context.csv
O handoff/chatgpt-f-sq-n3-common-indicators-20261123/F_Native_To_Matched_Bridge.csv
O handoff/chatgpt-f-sq-n3-common-indicators-20261123/Key_Years.csv
F handoff/chatgpt-f-sq-n3-common-indicators-20261123/Report.md
FM handoff/chatgpt-f-sq-n3-common-indicators-20261123/Run.py
OR handoff/chatgpt-f-sq-n3-common-indicators-20261123/Validation.json
```

### `93b8393350eb73dd5ebd803b1ace429aaf4dfe1b` (1件)

```text
F handoff/chatgpt-n3-gdp-gap-causal-attribution-20261123/N3_SQ_Annual_GDP_Gap_Decomposition_2026_2055.csv
```

### `9dcf953e949593e773bab906eb72577f0efec73e` (1件)

```text
F handoff/chatgpt-common-macro-demography-labor-productivity-diagnostic-20261123/SQ_Age_Sex_Employment_Cells_2026_2055.csv
```

### `a6387536959966f1e5a027286065fcb9355439e5` (18件)

```text
F handoff/chatgpt-sq-common-fiscal-20261126/Account_Mapping.csv
OR handoff/chatgpt-sq-common-fiscal-20261126/Annual.csv
F handoff/chatgpt-sq-common-fiscal-20261126/Connection_Status.csv
OR handoff/chatgpt-sq-common-fiscal-20261126/Consolidation.csv
F handoff/chatgpt-sq-common-fiscal-20261126/Custody.json
OR handoff/chatgpt-sq-common-fiscal-20261126/Dependencies.json
OR handoff/chatgpt-sq-common-fiscal-20261126/Diagnostics.csv
OR handoff/chatgpt-sq-common-fiscal-20261126/Fiscal_Residual.csv
OR handoff/chatgpt-sq-common-fiscal-20261126/Historical_SNA_FY2024.csv
OR handoff/chatgpt-sq-common-fiscal-20261126/Historical_SNA_Stocks_2024.csv
OR handoff/chatgpt-sq-common-fiscal-20261126/Initial_Conditions.csv
OR handoff/chatgpt-sq-common-fiscal-20261126/Key_Years.csv
F handoff/chatgpt-sq-common-fiscal-20261126/Manifest.json
F handoff/chatgpt-sq-common-fiscal-20261126/Report.md
FM handoff/chatgpt-sq-common-fiscal-20261126/Run.py
FM handoff/chatgpt-sq-common-fiscal-20261126/Runtime.py
OR handoff/chatgpt-sq-common-fiscal-20261126/Source_Bridge.csv
OR handoff/chatgpt-sq-common-fiscal-20261126/Validation.json
```

### `adb373d87c5beb68b35f84be9e504c84d67014e0` (5件)

```text
F handoff/chatgpt-common-macro-gdp-attribution-20261124/Custody.json
F handoff/chatgpt-common-macro-gdp-attribution-20261124/Event_Schedule.csv
F handoff/chatgpt-common-macro-gdp-attribution-20261124/Report.md
F handoff/chatgpt-common-macro-gdp-attribution-20261124/Run.py
F handoff/chatgpt-common-macro-gdp-attribution-20261124/Validation.json
```

### `b80f993232fff55800eb42d99ab85c92d1b354c9` (1件)

```text
F handoff/chatgpt-n3-pension-path-review-20261123/N3_Pension_Household_Government_Fund_Annual_Ledger.csv
```

### `c087a1a5af12b86cdb140d934754d75e5ee9c4ef` (1件)

```text
F handoff/chatgpt-n3-financing-authority-feasibility-20261123/N3_Central_Local_Financing_Legal_Authority_Map.csv
```

### `cb27577f359211310202c0af022a617a0b3f047e` (4件)

```text
F handoff/chatgpt-f-middle-income-financing-20261123/financing-sensitivity/Report.md
FM handoff/chatgpt-f-middle-income-financing-20261123/middle-income/Annual.csv
FM handoff/chatgpt-f-middle-income-financing-20261123/middle-income/Dependencies.json
FM handoff/chatgpt-f-middle-income-financing-20261123/middle-income/Run.py
```

### `d8136f93977a110769529852afb095aff86d0e65` (1件)

```text
F handoff/chatgpt-f-hyper-depreciation-retained-earnings-20261123/Runtime_Sources.json
```

### `da79ab621de27a1a2df8dd3edf050e4f02fac63a` (2件)

```text
F handoff/claude-f-sq-n3-common-indicators-verification-20261123/Custody_Verification.json
F handoff/claude-f-sq-n3-common-indicators-verification-20261123/Validation.json
```

### `f3fc96fce3195a02f4e1f96d94e4574963f6ea57` (1件)

```text
F handoff/chatgpt-n3-central-local-funding-accounts-20261122/Transfer_Consolidation_Algebra.csv
```

### `f6861604ce1107a42247b6407b877f704798c744` (18件)

```text
F handoff/chatgpt-sq-fiscal-completion-20261126/Account_Mapping.csv
OR handoff/chatgpt-sq-fiscal-completion-20261126/Annual.csv
F handoff/chatgpt-sq-fiscal-completion-20261126/Connection_Status.csv
OR handoff/chatgpt-sq-fiscal-completion-20261126/Consolidation.csv
F handoff/chatgpt-sq-fiscal-completion-20261126/Custody.json
OR handoff/chatgpt-sq-fiscal-completion-20261126/Dependencies.json
OR handoff/chatgpt-sq-fiscal-completion-20261126/Fiscal_Residual.csv
OR handoff/chatgpt-sq-fiscal-completion-20261126/Initial_Conditions.csv
OR handoff/chatgpt-sq-fiscal-completion-20261126/Key_Years.csv
F handoff/chatgpt-sq-fiscal-completion-20261126/Manifest.json
OR handoff/chatgpt-sq-fiscal-completion-20261126/Original_Reference.csv
F handoff/chatgpt-sq-fiscal-completion-20261126/Projection_Rules.csv
F handoff/chatgpt-sq-fiscal-completion-20261126/Report.md
FM handoff/chatgpt-sq-fiscal-completion-20261126/Run.py
OR handoff/chatgpt-sq-fiscal-completion-20261126/Sensitivity.csv
OR handoff/chatgpt-sq-fiscal-completion-20261126/Source_Bridge.csv
OR handoff/chatgpt-sq-fiscal-completion-20261126/Stock_Flow_Bridge.csv
OR handoff/chatgpt-sq-fiscal-completion-20261126/Validation.json
```

### `ff2e8c3d78d1c64c1d79f8d39dee3a9de786a6d8` (6件)

```text
F handoff/chatgpt-risk-specific-recovery-20261124/Annual.csv
F handoff/chatgpt-risk-specific-recovery-20261124/Custody.json
F handoff/chatgpt-risk-specific-recovery-20261124/Dependencies.json
F handoff/chatgpt-risk-specific-recovery-20261124/Report.md
F handoff/chatgpt-risk-specific-recovery-20261124/Run.py
F handoff/chatgpt-risk-specific-recovery-20261124/Validation.json
```

