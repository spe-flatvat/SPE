# SPE｜M20 正式格納版 Colab再現実行依頼
**Date:** 2026-12-02 JST
**Status:** HANDOFF / OWNER-APPROVED M20 SCOPE / EXECUTION REQUEST
**担当:** Gemini／Google Colab

## 目的・固定対象
正式格納されたM20「共通経済財政シミュレーション固定開発基準整備」を、新規Colab環境から保持タグ経由で取得し、全11段・121出力を実際に再生成する。前回ColabのX2（実行証跡不足）を補う。モデル変更、UI開発、政策採用、全国推計妥当性検証、全面再レビューは対象外。

Repository: spe-flatvat/SPE
正式格納固定Commit: cd7034983ebf857f7f1b343e87b9d16bdaaef4a0
[正式運用README](https://github.com/spe-flatvat/SPE/blob/cd7034983ebf857f7f1b343e87b9d16bdaaef4a0/engine/baselines/f-sq-n3-20261130/README.md)
[正式格納承認レシート](https://github.com/spe-flatvat/SPE/blob/9aa169cd9aff572c93961cfcb79df7fbd36ce54f/handoff/chatgpt-m20-formal-baseline-adoption-20261202/SPE_M20_Owner_Formal_Adoption_Approval_Receipt_20261202.md)

OwnerのTermux実行ログ（2026-12-02 21:09:30 JST）でタグ発行・リモート照合PASS：
| タグ | 注釈付きタグオブジェクト | peeled commit |
|---|---|---|
| m20-baseline-20261130-source | 46e26abfbf7b783ce2cd8697e922fd63eedf130d | cd441e1c24d79ebd0ea9eb718081bf201deeed68 |
| m20-baseline-20261130-claude-deps | d501d2aac6359657398d018af93531c4b074f15d | b1ef97216018c737e7675a9dced5b474ea457504 |

## 実行
1. Colabの新規使い捨てcloneを /content 等に作成。既存clone・キャッシュ・前回出力を流用しない。正式READMEに従いmainのみをcloneし、M20_ADOPTED_COMMIT=cd7034983ebf857f7f1b343e87b9d16bdaaef4a0 を設定してdetached checkout。保持タグ2件を明示fetchし、タグ型・タグオブジェクトSHA・peeled commitを上記と照合する。mainと保持タグ以外のhandoffブランチや個別SHAの追加fetchを成功条件の代替にしない。必要なら失敗を記録して別経路の診断を分離する。
2. 正式版 evidence/Dependencies.json の339レコードから41固定Commitを抽出し、各commitが取得可能かつ2タグのいずれかの祖先（同一含む）であることを確認。339固定原本の実バイトサイズ・SHA-256照合を実行し、既存Workの結果と区別する。タグ保護設定は本実行の必須条件ではない。
3. Python/Git/openpyxlの実バージョン、Colab環境、HEAD、タグ情報、実行開始終了時刻（タイムゾーン付き）、実コマンド、終了コードを記録。README指定のrequirements.txtを使用。認証トークン・秘密情報はログや成果物に含めない。
4. 正式版のRun.pyを実際に実行する。例（clone内、未作成の外部出力先を使用）：
```sh
d=engine/baselines/f-sq-n3-20261130
python -m pip install -r "$d/requirements.txt"
python -B "$d/Run.py" --root . --outdir ../spe-m20-output
```
stdout/stderrを保存し、パイプ使用時もPython自身の終了コードを取得する。全11段のPASS_BYTE_MATCH、files_compared=121、files_exact=121、終了コード0を確認。Run.pyの生成Validation.json、Dependencies.json、各段.log、実再生成ファイルを保持する。固定版Validation.jsonをコピーして実行結果と称さない。
5. 121件について生成側と固定参照側の実バイトSHA-256・サイズを照合し、段別件数・再生成ファイル相対パス・参照commit/pathを記録。固定evidence/Validation.jsonとの段別件数・feeds・主要数値の整合を確認。ランナーの総合PASSだけで件数不足を見逃さない。比較出力のAnnual_Comparison.csv、主要C/2055一般政府値（実質GDP、PB、条件付き債務）を保存する。差異は修正せず報告し、可能な範囲で他の検証を継続する。

## 成果引渡し
work/colab-handoff に handoff/colab-m20-reproduction-20261202/ を作成し、個別原本で格納する。main・既存タグ・既存正式資産は変更しない。ZIP禁止。
- Report.md：実行結果、環境、時刻、終了コード、固定取得経路、段別結果、残存事項。
- Execution.log：実行コマンドと実stdout/stderr、環境・タグ・終了コードの証跡（秘密情報除外）。
- Validation.json、Dependencies.json：今回実行で生成された原本。
- Dependency_Verification.json：41 Commit到達性・339件照合結果。
- Output_Verification.json：121件の生成側・参照側の実バイト照合結果。
- 各段の実行ログ、121再生成原本（段別相対パス維持）、主要比較CSV。重複コピー不要。
- Manifest.json：成果の相対パス・サイズ・SHA-256。自身を除外。
固定commitへのpush後、固定版から再取得し実バイト照合、取得リンク・commit・サイズ・SHA-256・保全結果を報告。必要ならCustody.jsonを別commitで格納し自身も事後照合する。push不能なら具体的制約を示し、利用可能な原本引渡し経路を提示。/contentのみの保存を保全完了としない。

## 判定・境界
正式版・タグ取得、41/339照合、11段/121出力一致、終了コード0、実行証跡と成果引渡しを区別して報告。既存Work/ClaudeのPASSを再利用するが自己実行の証拠と混同しない。後続Claude限定独立検証へ引き渡す。M20正式完了裁定はOwnerに留保。D1–D6/V1–V2/X1–X2の既存留保は維持し、今回の実行証跡で補えるX2の範囲のみ明示する。既存M19–25 HOLD、RP-023 HOLD、RP-024 PENDINGを維持。新規4AIレビュー・Finding Close・Freeze・政策正式採用は行わない。
