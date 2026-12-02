# SPE｜M20 正式格納・Colab再現成果 限定独立検証（Claude）

Version: 1.0（DRAFT）
Status: LIMITED INDEPENDENT VERIFICATION / NON_CANONICAL
Last Updated: 2026-12-02
Updated By: Claude（限定独立検証担当）

読み取り専用。main、DecisionLog、既存タグ、既存Colab成果、正式構成資産は変更していない。M20完了裁定はOwnerに留保する。M19–25 HOLD、RP-023 HOLD、RP-024 PENDING、既存留保は維持する。Finding Close・Freeze・政策採用・全国推計妥当性の承認は行っていない。

## 1. 総合判定

**PASS_WITH_LIMITATIONS**

- 正式格納版の同一性、保持タグによる41コミット・339原本の保持、Colab成果の134生成ファイルと121件の参照照合は、**今回自分で取得した実バイトで一致**した。不一致は0件。
- 留保は、Colab実行そのものを直接観測していないこと、実行環境の一部証跡（clone・pip・Git/openpyxlの版）が成果に残っていないこと、タグ保護設定を確認できないこと。いずれも計算内容の不一致ではない。

| 項目 | 判定 |
|---|---|
| 1 正式格納版の同一性 | PASS |
| 2 保持タグ・固定依存保持 | PASS（タグ保護設定のみ NOT_VERIFIED） |
| 3 Colab生成出力の実バイト照合（134件・121件・数値） | PASS |
| 4 ログ・証跡の相互整合（X2の補完範囲） | PASS_WITH_LIMITATIONS |
| 5 161ファイルの保全記録 | 受領時ハッシュとして記録（PASS_WITH_LIMITATIONS） |

## 2. 実施範囲

固定コミットを空のbare repoに取得して照合した。全11段の再実行、政策モデルの再レビュー、新規4AIレビューは行っていない。個別の照合値は `Verification.json`、実行コードは `Code/` にある。

## 3. 項目別結果

### 3-1 正式格納版の同一性
- main `cd703498…` の13原本＋`docs/DecisionLog.md` は、承認候補 `8641866a…` の `Candidate/` と**14/14一致**。`Candidate_SHA256.json` の13件（サイズ・SHA-256）も13/13一致。承認後に変わった箇所はない。
- 固定12原本は、基準 `cd441e1c…` の原本と**12/12バイト一致**（Run.py、GitRead.py、Stages.json、requirements.txt、evidence 8件）。新規は運用README（3,521 bytes）のみ。
- main側の差分は14ファイルの追加だけ（`git show --stat`）。
- README・DL-013を限定確認した。A1（M20の定義：DL-013）、A2（保持タグ2件）、A3（READMEの `$d` 定義と取得手順の訂正、題名の更新）、A4（Claude作成N3医療DRAFTは「固定参照・正式採用の対象外」）が反映されている。DL-013はM19–25 HOLD、RP-023 HOLD、RP-024 PENDINGの維持と、政策採用・全国推計妥当性・公開承認・既存HOLD対象の受入の対象外を明記している。
- 区別：Workの14件CUSTODY PASSは自己検証。上記は私が取得した実バイトでの独立照合。

### 3-2 保持タグと固定依存
- `m20-baseline-20261130-source`：注釈付きタグ、タグオブジェクト `46e26abf…`、peeled commit `cd441e1c…`。`m20-baseline-20261130-claude-deps`：注釈付きタグ、タグオブジェクト `d501d2aa…`、peeled commit `b1ef9721…`。いずれも期待値と一致。`git ls-remote` の peeled 値も一致。
- 既存環境の混入を避けるため、**空のbare repoにタグ2件だけを取得**して検証した（mainのオブジェクトは入れていない）。
- 41コミットは**すべてタグのみから到達可能**。39件は source タグ経由、`3c77eafc…`（N3医療DRAFT）と `da79ab62…`（共通指標検算JSON）の2件は claude-deps タグ経由のみ。
- `evidence/Dependencies.json` の339原本を、各コミットから取得してサイズ・SHA-256を照合し、**339/339一致**。
- タグ保護：rulesets API は空（`[]`）、tag protection API は404。権限不足と設定なしを区別できないため、**保護の有無は NOT_VERIFIED**。タグ削除・付け替えの防止は確認できていない。

### 3-3 Colab生成出力
- Colab固定版 `fa0597ba…` の161ファイルを取得（6直下＋23 comparison_outputs＋11 logs＋121 regenerated_outputs）。
- `Output_Verification.json` の**134件を実際の格納パスに対応付け、サイズ・SHA-256が134/134一致**（直下のDependencies.json・Validation.json、段別ログ11、生成原本121）。
- `Validation.json` の11段121件：各ファイルについて、Colab生成原本、固定参照commit/pathのgit取得値、記録されたregenerated／referenceの3者を照合し、**121/121一致**。段別件数は 7／11／7／6／10／7／11／11／13／15／23（合計121）で、記載どおり。feeds件数は 0／0／7／11／9／10／7／12／32／53／24 で、Execution.logの出力と一致。
- `comparison_outputs/`（23件）は `regenerated_outputs/comparison/` と全件同一。
- 主要数値：Validation.jsonのC／2055一般政府（実質GDP、PB、条件付き債務）の9値は `Annual_Comparison.csv` の値と完全一致（差0）。実質GDP（兆円）はSQ 672.548、F 686.428、N3 627.804。`Replayed_Main_Annual.csv`（270行）は、Colabの `Annual_Comparison.csv` の対応行と、共通18列で270/270一致。
- `Dependencies.json` と `Validation.json` のColab版は、正式格納版の evidence と同一バイト（SHA-256一致）。

### 3-4 ログ・証跡の相互整合とX2
- Report.md、Execution.log、段別ログ、Validation.json、Dependency_Verification.json、Dependencies.json、Output_Verification.json は相互に整合していた。確認できた事項：
  - 開始 21:19:51、終了 21:26:02（JST）、**371.142秒**、**終了コード0**、STDERR空。
  - **Python 3.13.18**、Linux 6.6.159+、glibc 2.39。コマンドは `python3 -B engine/baselines/f-sq-n3-20261130/Run.py --root . --outdir ../spe-m20-output`。
  - 採用コミット `cd703498…`、タグ2件の型・タグオブジェクト・peeled commitの一致記録。
  - Dependency_Verification.json：41コミットすべて available、39件が source タグ、2件が claude-deps タグの祖先（私の3-2の結果と一致）。レコード339、Dependencies.jsonのSHA-256も一致。
  - 11段すべて PASS_BYTE_MATCH。
- X2の補完範囲：前回不足していた「正式格納版コミットからの実行」「Python版」「実行時間・終了コード」「タグ解決」「41コミット到達性」は、成果の記録で補われた。上記の生成物は私が実バイトで独立照合した。
- **補われていないもの（留保）**：実行を私が直接観測していない（成果ファイルの記録による）。新規clone・fetch・pipの出力、Git／openpyxlの版、worktree作成と解除の記録はない。Output_Verification.jsonのoutdirは `/content/m20_clean/spe-m20-output` で、作業環境の初期状態（clean cloneであること）はログからは確認できない。Manifest.json・Custody.jsonはColab成果にない。
- X1、D1〜D6、V1〜V2は解消していない。引き継ぐ。
- 観察：`f_latest.log` に実質2055値が2つ（686.428、686.224）あるが、ケース別の出力であり、最終値は686.428で上記と一致。矛盾ではない。

### 3-5 161ファイルの保全記録
- 161ファイルの実バイトサイズ・SHA-256を `Verification.json` の `received_files_sha256` に記録した。
- 区別：**期待値のあるもの**＝生成134件（Output_Verification）、生成原本121件の参照（git取得）、Dependencies.json・Validation.json（正式evidence）。**受領時ハッシュのみ**＝Report.md、Execution.log、Output_Verification.json、Dependency_Verification.json と、comparison_outputsの重複コピー（regenerated側との同一性は確認済み）。受領時ハッシュは、Colab生成時との同一性を示すものではない。

## 4. 留保一覧
1. Colab実行の直接観測なし。ログ・成果の記録に基づく。
2. clone・pip・Git／openpyxlの版等の実行証跡なし（X2の残り）。clean環境の確認不能。
3. タグ保護設定の確認不能（NOT_VERIFIED）。
4. Colab成果にManifest.json・Custody.jsonなし。受領時ハッシュのみのファイルあり。
5. 全11段の再実行、モデル再計算は未実施（依頼対象外）。
6. X1、D1〜D6、V1〜V2、N3課税基盤の未校正、条件付き債務、固定アンカーは未解消のまま。

## 5. M20完了判断への見解（Ownerが裁定）
DL-013の完了条件は「正式格納、原本同一性、固定依存保持、正式格納版からの再現」。今回の独立確認で、前三者と、再現の成果（出力の実バイト一致）は確認できた。**技術面で完了を妨げる不一致は見つからなかった。** 判断材料としての留意点は、実行の直接観測がないこと（記録ベース）と、タグ保護が未確認なこと。タグ保護の設定（ruleset等）の有無はOwnerの管理画面で確認できる。完了裁定は、本検証を一資料としてOwnerが行う。

## 6. 成果物
- `Report.md`（本書）、`Verification.json`（個別照合）、`Code/check_deps.py`・`Code/check_colab.py`・`Code/check_numbers.py`、`Manifest.json`（自身除外）。保全記録 `Custody.json` はpush後の別コミットで格納する。
