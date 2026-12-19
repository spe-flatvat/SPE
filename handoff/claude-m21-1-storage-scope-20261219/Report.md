# SPE M21-1｜B系列開発成果の収納対象特定・固定依存関係回収（Claude）

作成 2026-12-19 JST。DRAFT／**収納準備**。依頼書固定Commit `f72b5eb30000aa61bf8fc645a034079d96ae8a6f`（`work/chatgpt-handoff`、`handoff/claude-m21-1-storage-scope-request-20261219/Request.md`）。

新規モデル開発・再計算・新規感度・全系列再現・UI改修は行っていない。mainへの書込、保護タグ作成、公開反映、Acceptance、Finding Close、DecisionLog、Freeze、正式採用、HOLD解除にも触れていない。RP-023／M19–25 HOLD、RP-024 PENDING、M20固定基準・名目アンカーHOLD、B12-7課税ベース改定留保、既存Finding非Close、N／C3対象外、R4繰延を維持。GDPの増加は採用基準にしていない。**本件は「収納準備完了」であり「main収納完了」ではない。**

## 1. 固定入力（読み取り専用）

| 対象 | 固定SHA | 場所 |
|---|---|---|
| main（HEAD） | `792e9d9012a844f50e1433d29ca0393c601a700f` | `git ls-remote` で取得（Logs/Fixed_Refs.log）。151ファイル |
| B12-12 | `2812582f56f0e9e2cf564cf3c00732934c14c6db` | `handoff/rp024-b12-12-integrated-full-series-20261219/`（68ファイル） |
| B12-14 | `4305016a334931046fbdf53a4e77c7fc1b417581` | `handoff/rp024-b12-14-crisis-financing-integration-20261219/`（68） |
| B12-15（Claude） | `ec8f9ded4cea3bf70c820c26efc098bdb487d4b6` | `handoff/claude-rp024-b12-15-crisis-financing-independent-check-20261219/`（30） |
| B12-16（Claude） | `548623a1661add542f991f569b8e2e7f4aa84a49` | `handoff/claude-rp024-b12-16-fiscal-cap-discontinuity-20261219/`（16） |
| B12-12独立検算（Claude） | `868306a02d299aaca9d8df6a6482e31e8b11302a` | `handoff/claude-rp024-b12-12-independent-check-20261219/`（30） |
| 固定エンジン（B11-4） | `3357cf16337a575635fbfd8dbcb4204b20fb874e` | `handoff/rp024-b11-4-integrated-full-series-20261218/`（9ファイルを使用） |
| M20固定基準 | main既存 | `engine/baselines/f-sq-n3-20261130/`（13ファイル。不変） |

## 2. 結果の要約

| 区分 | 件数 | 判定 |
|---|---:|---|
| 収納台帳（Storage_Inventory.csv） | 385行・固定コミット36 | 全行を空bareへのGitHub再取得で実バイトSHA-256・サイズ照合：**385/385一致** |
| うち既存台帳（実行時依存記録・Source_Receipts・Manifest）の期待値と一致 | 327 | 一致（不一致0） |
| うち今回初めて実バイトを記録（期待値となる既存台帳なし） | 58 | 取得成功・実バイト記録（Fetch.pyの固定取得31、M20既存13、各納品フォルダのManifest.csv／SHA256SUMS.txt 10 等）。コミットSHAは内容アドレスのため不変性は担保される |
| 台帳整合検査（Results/Checks.csv） | 15 | PASS 15／FAIL 0 |
| 静的依存診断（Dependency_Map.csv） | 761辺 | 固定依存381、import 283、動的実行パターン36、SHA参照36、パス文字列25。走査対象 `.py`／`.sh`／Settings.json／Stages.json 50ファイル |
| 衝突確認 | 0件 | 新規追加185候補とmain 151ファイルの同名パス衝突なし。M20 13ファイルは不変 |

件数は区分ごとに別計上（再現0＝新規ネイティブ実行なし、内部評価0、独立検算0＝既存の同版検算を再利用、静的診断・取得照合は上表、UI検証0＝既存結果の引継ぎのみ）。

### 2.1 固定成果の識別（要求項目2）

- **B12-12 政策準拠OFF**: 36系列・1,080年次。主要ランナー `Run_Full.py`、分析 `Analyze_Full.py`、比較UI `Build_UI.py`／`Check_UI.py`、`Comparison_Standalone.html`。
- **B12-14 診断ON**: 36系列・1,080年次。うち**危機27系列810年次を実計算**、**平時9系列270年次はOFFから再利用**（同一性は固定コードと内部実行で確認）。内部VAT補助270年次は**別計上**（`Internal_VAT_*.csv`）。ランナー `Run_Financing.py`、分析 `Analyze_Financing.py`。
- **設定・政策入力**: `Cases.json`／`Jobs.json`／`Patches.json`、B12-12の `Fixed_B1210_*.csv`／`Fixed_B1211_*.csv`、B10-3の `Settings.json`、B10-4の `Settings.json`／`Finance.py`、M20鎖のStages等。
- **固定エンジン**: B11-4の Run.py／Fetch.py／Allocation.py／Analyze.py／Integrate.py／UI.py／git／Manifest.csv／Fixed_Inputs.json。`Native_Entry.py` は実行時にB10-5固定のRun.pyから生成される（生成物依存。納品原本ではない）。
- **既存の自己検証・独立検算（同版PASSの再利用）**: Claude B12-12検算 `868306a0…`（FAIL 0、再現・UI含む）、B12-15 `ec8f9ded…`（検算46件 PASS36／INFO10／FAIL0、UI19件 PASS15／INFO3／未検証1、ON27系列810年次の再実行で数値差0）、B12-16 `548623a1…`（22件 PASS15／INFO7／FAIL0）。本件は再実行していない。

### 2.2 依存の追跡範囲（要求項目3・5）

台帳に載せた依存（カテゴリ別）: 納品原本（B12-12 68／B12-14 68／Claude 3件75）、B11-4エンジン9、エンジン静的参照4、実行時記録された固定依存32＋受領原本85、`Fetch.py` PINSが展開する31（B10-5／B10-4／B10-3／B11-1／B10検算の固定ファイル）、main既存M20 13。B10-5 `Native_Dependencies.json` のOFF経路が展開する依存は、上記実行時記録の集合に**すべて含まれる**（追加行0）。

**追跡できた範囲**: 実行時依存記録、`Fetch.py` のPINS展開、エンジンのPIN定数・`fetch()` 文字列参照、`.py`／`.sh`のimport（stdlib／エンジンモジュール／同ディレクトリ兄弟／外部ライブラリ）、動的実行パターン（subprocess、curl、worktree、exec、`importlib`）、40桁SHAと `handoff/` パス文字列。

**未確認（誤って「確認済み」としない）**: Remaining_Items.md §4に列挙。要点は、(a) 旧M20鎖ステージの静的import（`C4` `Supply` `Capital` 等。実行時依存記録に現れない）、(b) ledger外の40桁SHA 17件（M20 Stages.json 13件はmain既存M20基準が管理。実行経路との対応は未確認）、(c) エンジン`fixed_blocks` のB11-2／B11-3ケース別CSVの到達可否、(d) numpy／pandas／Playwrightの版、(e) 36コミットの枝からの到達可能性。**取得できなかったファイル・コミットは0件**（未取得による欠落はなし）。

### 2.3 収納区分と配置候補（要求項目4）

Storage_Inventory.csv の `storage_class`／`storage_candidate`：新規追加185（約23.7MB）、参照のみ166（固定コミット参照。うち別フォルダの同一バイト14）、中間引継ぎ保持21（ログ）、既存13（M20。不変）。候補は `engine/rp024/…` と `reviews/RP-024/…`（新設案）で、`engine/baselines/` には置かない。詳細・最小差分の候補・衝突確認は **Main_Layout_and_Conflicts.md**。

## 3. 引き継ぎ・留保

B12-16の説明注記4件、B12-15の記載漏れ補足（F A南海の財政回復 OFF 2051→ON未達）、既存Finding（B12-5 C5、B12-6 F3-1、B12-9 C8、B12-12報告丸め差：非Close）、公開候補向け説明補足／実機確認／平時ON直接確認の要否、C系列Pyodideは別開発、B12-7留保、B13以降の既定項目（取得記録には見当たらない＝未確認）は **Remaining_Items.md**。

## 4. 作成側の誤り・環境適応の開示

- 初回の誤りと修正（エンジンファイル漏れ、静的参照の取りこぼし、重複判定の過大、B系列対応の名前置換）は `Logs/Checker_initial_notes.log`。いずれも作成側の誤りで、固定成果の不備ではない。
- 環境: 本環境 Python 3.13（納品記載3.12）。本件の取得照合は標準ライブラリと `git` のみで、`raw.githubusercontent.com` には依存しない。
- 許容値: バイト・SHA-256は完全一致のみ。事後に緩めていない。

## 5. 作成物

`Report.md`、`Storage_Inventory.csv`（`Results/`）、`Dependency_Map.csv`（`Results/`）、`Main_Layout_and_Conflicts.md`、`Remaining_Items.md`、`Reproduce.md`、`Code/`（Retrieve_Verify.py、Build_Ledger.py、B_Series_Status.py、Check_Ledger.py）、`Results/`（Retrieval_Results.csv、Checks.csv、B_Series_Status.csv、Unresolved_References.csv、Ledger_Summary.json）、`Logs/`、`Manifest.csv`、`SHA256SUMS.txt`。個別原本のみ。ZIPなし・既存上書きなし。

要求どおりの配置: `Storage_Inventory.csv`、`Dependency_Map.csv` は `Results/` に置いた（フォルダ直下ではない）。

## 6. 自己言及と保全規則

本Reportは自身の固定Commit・本Reportのバイトを記載しない（固定Commit、取得経路、所要時間、事後照合の結果は納品後のチャット報告に記載）。Manifest.csv（path,bytes,sha256）とSHA256SUMS.txtは自分自身を載せず、SHA256SUMS.txtはManifest.csvを含み、Manifest.csvはどの台帳（SHA256SUMS.txt）も載せない。格納後に別の空bareから固定Commitで再取得し、全原本の実バイトSHA-256・サイズをManifest・SHA256SUMSと照合する。
