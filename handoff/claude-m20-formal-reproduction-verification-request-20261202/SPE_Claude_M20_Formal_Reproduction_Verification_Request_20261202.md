# SPE｜M20 正式格納・Colab再現成果 限定独立検証依頼
**Date:** 2026-12-02 JST
**Status:** HANDOFF / LIMITED INDEPENDENT VERIFICATION REQUEST
**担当:** Claude

## 目的
M20正式格納版の同一性、保持タグによる固定依存保持、Colabで実際に生成された出力と実行証跡を独立確認し、OwnerのM20完了判断に必要な結果を引き渡す。既存検算・格納前レビューを再利用し、全11段の再実行や政策モデルの全面再レビューは要求しない。

## 固定資料
Repository: spe-flatvat/SPE
- 正式格納 main: cd7034983ebf857f7f1b343e87b9d16bdaaef4a0 / engine/baselines/f-sq-n3-20261130/ および docs/DecisionLog.md (DL-013)
- Owner承認候補: 8641866a9012ed76ba093542a41b0cc4a2e6009c / handoff/chatgpt-m20-formal-baseline-adoption-20261202/
- Owner裁定レシート: 9aa169cd9aff572c93961cfcb79df7fbd36ce54f / handoff/chatgpt-m20-formal-baseline-adoption-20261202/SPE_M20_Owner_Formal_Adoption_Approval_Receipt_20261202.md
- [Colab実行依頼書](https://github.com/spe-flatvat/SPE/blob/f776846dc8adaf18da51646b907aa9fde1d7938c/handoff/gemini-m20-colab-reproduction-request-20261202/SPE_Gemini_M20_Colab_Reproduction_Request_20261202.md)
- [Colab成果固定版](https://github.com/spe-flatvat/SPE/tree/fa0597bae0ff61c2a6cef9c1e24c48af0f9b08ed/handoff/colab-m20-reproduction-20261202)（161ファイルの存在をChatGPTがtreeで確認。実バイト未照合）
- 既存基準: cd441e1c24d79ebd0ea9eb718081bf201deeed68
- Claude既存検証: 120e823254818624f2813f6be983af12e5d84f88（経済財政）、b1ef97216018c737e7675a9dced5b474ea457504（前回Colab）、7e14fefc2aa42401a4458a8e52685dae175a2a6e（格納前限定レビュー）

## 検証事項
1. 正式格納13原本＋DecisionLogの承認候補との同一性を実バイトで確認。固定12原本の基準版一致、A1〜A4・DL-013・運用README・HOLD境界を限定確認。承認後に変わった箇所があれば明示。既存Workの14件CUSTODY PASSと自己検証を区別する。
2. 保持タグ2件を独立取得し注釈付き型・オブジェクト・peeled commitを照合する。
   - m20-baseline-20261130-source: 46e26abfbf7b783ce2cd8697e922fd63eedf130d → cd441e1c24d79ebd0ea9eb718081bf201deeed68
   - m20-baseline-20261130-claude-deps: d501d2aac6359657398d018af93531c4b074f15d → b1ef97216018c737e7675a9dced5b474ea457504
   Owner Termux事後照合日時 2026-12-02 21:09:30 JST。正式版とタグのみから41固定Commitへの到達性を確認し、正式evidence/Dependencies.jsonの339原本を実バイトSHA-256・サイズ照合する。既存環境のオブジェクト混入に注意。タグ保護設定は確認可能なら記録、不可なら留保。
3. Colab固定成果を取得し、Output_Verification.jsonの134生成ファイル記録を実際の格納パスに対応付け、実バイト照合する。Validation.jsonの11段121件について、生成原本と固定参照commit/pathの双方を取得しSHA-256・サイズを独立照合。段別7/11/7/6/10/7/11/11/13/15/23件、feeds、主要C/2055一般政府数値、比較CSVの整合を確認する。全モデルの再計算は不要。
4. Report.md、Execution.log、段別ログ、Validation.json、Dependency_Verification.json、Dependencies.json、Output_Verification.jsonを相互照合。実行時間371.142秒、終了コード0、Python3.13.18、11段PASS記録がある。X2の前回不足がどこまで補われたか、ログから確認できることと実行を直接観測していないことを区別する。新規clone・取得コマンド・Git/openpyxlバージョン等の証拠がなければ留保する。X1やD1〜D6/V1〜V2を勝手に解消しない。
5. Colab成果のManifest.json/Custody.jsonは固定版で404、Dependency_Verification.jsonは41 commitの到達性記録のみ、Output_Verification.jsonは134生成側記録であることをChatGPTが確認済み。不足は既存原本の独立取得・照合で可能な範囲を補う。161ファイルの実バイトサイズ・SHA-256を記録し、既存の期待値があるものは照合、ないものは受領時ハッシュとして区別。Colab生成時との全件同一性を期待値なしに宣言しない。元成果を変更せず、未取得・不一致・証跡不足を限定して報告。全面再実行やOwnerへの再提出要求を自動追加しない。

## 成果引渡し
Branch: work/claude-handoff
Directory: handoff/claude-m20-formal-reproduction-verification-20261202/
Report.md（総合判定、各項目、実施範囲、留保、M20完了判断への見解）、Verification.json（個別照合結果・取得元・期待値・実測値）、必要な実行検証コード・ログを個別原本で格納する。Manifest.jsonで成果のサイズ・SHA-256を記録（自身除外）。push後固定commitから再取得し実バイト一致を確認、必要ならCustody.jsonを別commitで格納し自身も照合。固定commit、リンク、Report.mdサイズ・SHA-256、保全結果を報告。ZIP禁止。取得不能時は具体的制約を示し可能な部分を継続する。

## 境界
新規4AIレビューではない。M20完了裁定はOwnerのみ。main、DecisionLog、既存タグ、Colab成果、正式資産を変更しない。M19–25既存HOLD、RP-023 HOLD、RP-024 PENDING、既存留保を維持。Finding Close、Freeze、政策正式採用、全国推計妥当性承認は対象外。既存PASSを維持し、今回の独立確認と区別する。
