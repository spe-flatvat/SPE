# SPE RP-024｜Version 1.0 公開候補回収・中断作業再実行報告

- 記録日時：2026-12-29 09:55:06 JST
- Status：RECOVERED / LINUX REPRESENTATIVE RUNS VERIFIED / RP-024 PENDING / PUBLICATION PREPARATION
- Repository：spe-flatvat/SPE
- 回収対象：`fa3909cbeb328fc47d4194fb82e5482130a3fa1b`
- 正式main：`5b03c4e0ce8d91f8cb943c479c719f6fe1f8e1f1`
- 確定実計算：`21882d6961c67abf0a6af2b65a1ef1c31611d02d`
- 生CSV固定：`b89f42059660db3952b0901e191f758e4749a551`
- 既存原本保全照合台帳：`f1520fc5b5185c7c0daf0a30d9ddcc26b72e6d38`

## 1. 回収経緯・実成果

着手時のhandoff headは `2129c6ec7948b1e6455644e6225a8c8166e93c57`。旧B0比較・上級案内が残っていたため更新作業を開始。作業中に先行担当の正式V1公開候補 `fa3909cbeb328fc47d4194fb82e5482130a3fa1b` が格納されたため、重複して生成したローカル候補を採用せず、その固定版を新規worktreeに回収した。回収39/39ファイルのGit blob一致を自己確認し、SHA-256・サイズを台帳に記録。

README・公開入口・READ導線、初級 `public/compare/index.html`、上級案内MD/HTML・Notebook、モデル前提・残存課題を回収。中級 `public/simulate/index.html` は別担当納品待ち。mainは未変更。

## 2. 回収版の数値・機能照合

- 正式main Data/Annual_Comparison.csv の1,620行（B0 720、本線720、100%感度180）と固定候補 Candidate_Annual_30Y.csv の対応行・全列を完全一致確認。
- 比較HTMLの本線24＋感度6、30年、26指標、23,400値（欠損判定を含む）を固定年次台帳・生CSVへ独立照合し、不一致0。
- 補足指標の Volume_Measure_Annual.csv と Kernel_ON_Annual.csv 各30件、60/60件サイズ・SHA-256一致（過去固定版からの再利用原本を含む）。全3,179生CSVの再取得・自己検証とは異なる。
- JavaScriptをNode VM模擬DOMで10条件組合せ・260指標選択確認。年次表・累計・欠損処理・相対リンク確認。実ブラウザはChromiumのOSラッパーはあるが /usr/lib/chromium/chromium 本体が存在せず、起動不能。実画面・スマートフォン表示の確認は未了。
- 旧B0の本線混入なし。初期表示・グラフ構成のOwner確定は未了。

## 3. Linux中断経路の再実行

信頼済み環境CAをGIT_SSL_CAINFOとして指定し、TLS検証を無効にせずGitHub固定版取得に成功。Python 3.12.16／numpy 2.3.5／pandas 2.2.3／scipy 1.17.0が全て指定版一致。正式 `run.sh setup` 完走、依存437原本照合PASS。回収した新版Notebookのコード全セルを標準フラグ（RUN_CALC=False）で順次実行し、正式版取得・計算済み台帳読取を確認。

Notebookの代表3条件と同じ正式Config/Main.txtの3行を未改変で抽出、正式 `Run_Cases.sh` に渡して固定環境で実計算。NbのRUN_CALC=Trueセルが別途作る隔離環境へのpip導入とGoogle Colab実環境の全セル実行は未検証であり、Notebook全セル実計算ONを直接実行したとは扱わない。

| ケース | 実行秒 | 年次 | 2055実質GDP（兆円） | 2027–55累計実質GDP | 年次実質GDP最大差 | 生CSV一致 |
|---|---:|---:|---:|---:|---:|---:|
| FINAL50_GM_CP_P_SQ | 207 | 29 | 429.184370276680 | 14050.117175013 | 0.0 | 106/106 |
| FINAL50_GM_CP_P_F | 210 | 29 | 421.474102399587 | 14042.506017865 | 0.0 | 107/107 |
| FINAL50_GM_CP_P_N3 | 199 | 29 | 374.153755383707 | 13905.675066077 | 0.0 | 106/106 |


全3条件正常終了、対象319/319生CSVが既存固定保全台帳のサイズ・実バイトSHA-256と完全一致。既存固定原本と同一のため同じCSVの二重保全は行わず、下記照合台帳で今回の再実行を記録。新規30条件や全3,179件の独立再計算・保全PASSとはしない。

## 4. Owner裁定の限定注記反映

就業者負担軽減支援金に関するOwner裁定固定Commit `dda7906e64155a5289cf81c9be350ca6a40d515e`（PUBLICATION NOTE ONLY）に従い、施策比較MD/HTML、SQ MD/HTML、初級比較HTMLに承認文言を反映。給付項目の個別識別不能であり未反映／反映済みを断定しない。Fの還元は別政策規則。比較HTML埋込みデータ及び状態JSONは完全不変。モデル・入力・政策規則・確定計算・main変更なし。

## 5. 証拠

- [回収39ファイル台帳](V1_Recovered_Candidate_Manifest.csv)
- [生CSV60件原本照合](V1_Recovered_Raw_Verified.csv)
- [代表3条件319件再実行SHA-256照合](V1_Reexecution_SHA256_Verification.csv)
- [セットアップログ](V1_Setup.log)、[代表実行終了ログ](V1_Representative_Batch.log)
- [Notebook標準実行ログ](V1_Notebook_Default.log)
- [比較照合ログ](V1_Comparison_Verification.log)、[Node模擬DOM検査ログ](V1_UI_Node_Verification.log)

## 6. 残件

中級Pyodide正式成果の接続・実環境確認、Colab実環境確認、実ブラウザ表示・Owner初期表示裁定、4AI公開前レビューと指摘反映、Owner正式公開承認。RP-024 PENDING、RP-023／旧M19–25 HOLD、M24 COMPLETEDを維持。main格納・公開承認・正式Acceptance・Finding Closeを実施しない。
