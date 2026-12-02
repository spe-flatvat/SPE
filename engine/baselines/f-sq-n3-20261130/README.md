# M20｜11月30日固定開発基準の再実行

**Version:** 1.0
**Status:** Fixed
**Last Updated:** 2026-12-02
**Updated By:** Project Owner

F／SQ／N3の2026〜2055年共通経済財政比較を再現するための固定開発基準。M20の完了には正式格納、原本同一性、固定依存保持、正式格納版からの再現実行を要する。再現実行は後続Colabで行う。

## 取得と実行

Python 3.10以上、Git、Linux互換シェル、worktreeを作成できるローカル領域を用意する。既存Linux実績はPython 3.12.14、openpyxl 3.1.5。実行中に一時的なdetached worktreeと外部出力を作るため、Colabでは /content 等に使い捨てcloneを置く。終了時に一時worktreeを解除する。強制中断時は使い捨てcloneごと片付けられる。

```sh
git clone --single-branch --branch main https://github.com/spe-flatvat/SPE.git spe-m20
cd spe-m20
# M20_ADOPTED_COMMIT に、引渡しで提示された正式格納SHAを設定する
git checkout --detach "${M20_ADOPTED_COMMIT:?Set the fixed M20 adoption commit}"
git fetch --no-tags origin \
  refs/tags/m20-baseline-20261130-source:refs/tags/m20-baseline-20261130-source \
  refs/tags/m20-baseline-20261130-claude-deps:refs/tags/m20-baseline-20261130-claude-deps
test "$(git rev-parse 'm20-baseline-20261130-source^{}')" = cd441e1c24d79ebd0ea9eb718081bf201deeed68
test "$(git rev-parse 'm20-baseline-20261130-claude-deps^{}')" = b1ef97216018c737e7675a9dced5b474ea457504
d=engine/baselines/f-sq-n3-20261130
python -m pip install -r "$d/requirements.txt"
python -B "$d/Run.py" --root . --outdir ../spe-m20-output
```

出力先はリポジトリ外の未作成ディレクトリを指定。タグ2件から固定41コミットを解決する。各段の固定checkoutと依存は [Stages.json](Stages.json) と [Dependencies.json](evidence/Dependencies.json) を参照。実行時は照合一致した再生成原票を下流へ渡し、固定Aアンカー等は元入力を参照する。既存Linux実行は11段・121出力一致。正式格納版のColab固有実行証跡は後続で取得する。

## 採用範囲と証拠

固定原本の元は cd441e1c24d79ebd0ea9eb718081bf201deeed68 の handoff/chatgpt-baseline-consolidation-20261130/。運用README以外の12件は元実バイトを保持する。[元README](evidence/README.md)、[Manifest](evidence/Manifest.json) の NON_CANONICAL_BASELINE、[Custody](evidence/Custody.json) は取得当時の来歴。正式な採用範囲はDecisionLogのM20裁定に従う。

3c77eafc2073fdaba4c129164817d2f57c9421b9 の Claude作成N3医療DRAFT は dynamics・redemption・fiscal_base・n3_fiscalで実行される固定参照。DRAFTそのものの政策的・数理的な正式採用は対象外。da79ab621de27a1a2df8dd3edf050e4f02fac63a の2 JSONはランナーが読む来歴・検証記録。M19–25の既存HOLD対象とRP-023のHOLD、RP-024のPENDINGを維持する。

推計妥当性と既存Colab固有実行証跡はNOT_VERIFIED。条件付き債務・調達、非採用感度、未校正のN3全国課税基盤、未実装・比較不能項目を識別する。[D1〜D6・V1〜V2](evidence/References.md) と [X1〜X2](https://github.com/spe-flatvat/SPE/blob/b1ef97216018c737e7675a9dced5b474ea457504/handoff/claude-colab-result-verification-20261201/Report.md) の留保を引き継ぐ。政策の正式採用、全国推計妥当性、公開、旧HOLD対象の受入・クローズは本件の効力の範囲外。
