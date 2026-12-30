# 研究計算の再現手順

Python 3.12.16、NumPy 2.3.5、pandas 2.2.3、SciPy 1.17.0。正式V1の固定コミットは 5b03c4e0ce8d91f8cb943c479c719f6fe1f8e1f1。以下は研究専用の新規作業領域で実行する。 `pkg` は固定版の engine/m24_v1、`delivery` は本フォルダ、`root` は計算用の空きパス。すべて絶対パス。

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
bash "$pkg/run.sh" setup "$root"
patch --batch --forward -d "$root/stages/bank_cb" -p1 < "$delivery/code/Work_Stage.patch"
python "$delivery/code/Structural_Patch.py" "$root/stages/bank_cb"
bash "$pkg/Run_Cases.sh" "$pkg/M22" "$root" "$delivery/config/Reference.txt" "$pkg/Inputs" 2
cp "$delivery/code/InvestmentResponse.py" "$root/stages/bank_cb/"
python "$delivery/code/Investment_Patch.py" "$root/stages/bank_cb"
for cfg in Primary50 Primary30 Response Sensitivity; do
  bash "$pkg/Run_Cases.sh" "$pkg/M22" "$root" "$delivery/config/$cfg.txt" "$pkg/Inputs" 2
done
```

Work_Stage.patch は正式V1の研究複製に対する差分で、先行Workの routed ステージと適用後の全ファイルが一致した。複製から実行後にルートを変更する場合、実行済みケースは固有名を維持する。Slack_Patch.py は診断専用の別複製で使う。個別ドライバの終了コードと受理年、残差を確認する。Run_Cases.sh 自体の終了コードだけでケースの成功を判定しない。

Claudeの固定元は d47e0edbc5d2e85ae29d96f9c313032442d0ba11 の handoff/claude-v1-real-economy-structural-improvement-20261231/final。32点を取得し、同梱マニフェストとサイズ・SHA-256が一致した。Claudeの生CSV原本索引を取得済みだが、索引が指す生CSVはこの照合の対象外。
