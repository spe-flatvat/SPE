# SPE｜Colab実行成果 限定独立検算依頼
発出日：2026-12-01
Status: Owner発出後実行
Repository: spe-flatvat/SPE
担当: Claude
成果格納: work/claude-handoff / handoff/claude-colab-result-verification-20261201/

## 1. 目的・対象
12月1日のOwner/Gemini Colab実行成果の独立検算。既存モデルの全面再検算ではない。
主対象: work/colab-handoff、報告された短縮Commit d771c57（基点 cd441e1、途中881b676）、handoff/colab-handoff-20261201-result/。
依頼書作成時のChatGPT GitHub連携では d771c57 のcommit取得が422、branch取得が404。完全SHA未確定。Claudeは自ら固定commitを解決し、対象5原本を確認すること。別版や最新mainへの代替は禁止。取得不能なら対象部分のみSTOP、基準資料の確認等は継続し、必要な最小限の情報（完全SHAまたは公開済み固定リンク）を報告する。
報告サイズ（期待値、独立確認前）:
- spe_comparison_report.html 47334 bytes
- sq_f_n3_cumulative_all_cond_scope.csv 3393 bytes
- sq_f_n3_cumulative_condA_gen_gov.csv 354 bytes
- sq_f_n3_key_years_all_cond_scope.csv 15855 bytes
- validation_summary.json 77112 bytes

## 2. 固定照合基準
- work/chatgpt-handoff: cd441e1c24d79ebd0ea9eb718081bf201deeed68 / handoff/chatgpt-baseline-consolidation-20261130/ （Run.py, Stages.json, Dependencies.json, Validation.json, Report.md, Replayed_Main_Annual.csv等）
- work/chatgpt-handoff: 235d6e78e4c57d5335a26d8abe0da9429b3462a8 / handoff/chatgpt-common-economic-fiscal-comparison-20261129/ （Annual_Comparison.csv, Key_Years.csv, Cumulative_Comparison.csv等）
- work/claude-handoff: 120e823254818624f2813f6be983af12e5d84f88 / handoff/claude-common-economic-fiscal-verification-20261129/
- work/claude-handoff: f864780f7ba49f56f62f68adb8428de9188ae8c9 / handoff/claude-chatgpt-visual-report-verification-20261129/
既存PASS_WITH_LIMITATIONSを再利用。推計妥当性NOT_VERIFIED維持。

## 3. 検算指示
1. 主対象5原本を固定版から実バイト取得しSHA-256・サイズ・取得経路を記録。期待サイズと比較。送信元の期待SHAがない場合は独立取得ハッシュの記録であり送信元同一性の証明とは区別。
2. validation_summary.jsonの実際の構造を確認し、基準版Stages/Validation/Dependenciesと照合。報告された11段PASS_BYTE_MATCH、121原本一致、終了コード0、6m2.255sのうち証跡が支持する範囲を明示。上流再生成24入力の接続、Aマクロ固定原票再利用、C/D再計算、財政・感度・比較の区別を維持。JSON申告の確認をColab実環境の独立再実行や121実バイト自己検証と称さない。Notebook・ログ・全再生成原本が未格納なら未確認とする。11段全面再実行は原則不要。
3. CSV3原本を独立コードで解析。キー・重複・欠損・条件・主体・年・単位・符号・丸め・N/Aを確認。Key yearsは固定統合年次原票から対応行を抽出して全比較可能セルを照合。累積は固定年次原票から独立集計し、期間・基準年・差分方向・フロー/ストック区別を検証。条件A一般政府の抽出CSVと全条件全主体CSVの対応を確認。集計定義不明は推測でPASSにしない。比較対象外と許容誤差を明記。
4. HTMLの実際のデータ・表示をCSVおよび固定原票と照合。条件・主体・年・累積・単位・ラベル・符号・N/A・条件付き債務・非採用推計の表示境界を確認。実装された操作をブラウザで試験し、外部依存・JSエラー・表示崩れを確認できる範囲で記録。ブラウザ未実行なら静的検査と区別。存在しない操作機能を要求しない。
5. D1–D6、V1/V2の今回成果への影響のみ確認。既存指摘の修正・Close、新規政策校正、全国推計妥当性評価は対象外。差異は原因・影響範囲・修正候補を報告し、対象原本を変更しない。
6. 実行可能な独立検算を実施し、PASS/PASS_WITH_LIMITATIONS/FAIL/NOT_VERIFIED等を根拠とともに区別。取得不能部分は限定STOP、可能部分を継続。既存PASSを無効化しない。

## 4. 成果・引渡し
Report.md、Independent_Check.py等の実際に使用した検算コード、Check_Results.csv、Discrepancies.md、Coverage.csv、Manifest.json、必要なブラウザ証跡・保全記録を個別原本で指定Claude側handoffへ格納。各成果の実バイトSHA-256・サイズを記録し固定Commitから事後取得照合。保全記録追加後の最終固定Commitも明示。ZIP禁止。CUSTODY PASSは実際に照合した範囲に限定。
報告は対象完全SHA、実施件数、数値差異、未確認範囲、成果固定リンク、保全状態を簡潔に示す。検算不能を計画書で代替しない。

## 5. 権限
Owner発出後、読取・限定独立検算・Claude側handoff成果書込み・保全を一括実施。main、ChatGPT/Colab側branch、対象原本、DecisionLog、正式Acceptance、Finding Close、Freeze、Canonical化を変更しない。RP-023/M19–25 HOLD、RP-024 PENDING維持。追加レビューや承認ゲートを新設しない。
