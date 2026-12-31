# 研究計算の再現手順

Python 3.12.16、NumPy 2.3.5、pandas 2.2.3、SciPy 1.17.0。正式V1の固定コミットは 5b03c4e0ce8d91f8cb943c479c719f6fe1f8e1f1。以下は研究専用の新規作業領域で実行する。 `pkg` は固定版の engine/m24_v1、`delivery` は本フォルダ、`root` は計算用の空きパス。すべて絶対パス。

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
bash "$pkg/run.sh" setup "$root"
patch --batch --forward -d "$root/stages/bank_cb" -p1 < "$delivery/code/Work_Stage.patch"
python "$delivery/code/Structural_Patch.py" "$root/stages/bank_cb"
for cfg in Reference_Short Reference; do
  bash "$pkg/Run_Cases.sh" "$pkg/M22" "$root" "$delivery/config/$cfg.txt" "$delivery/inputs" 2
done
cp "$delivery/code/InvestmentResponse.py" "$root/stages/bank_cb/"
python "$delivery/code/Investment_Patch.py" "$root/stages/bank_cb"
for cfg in Primary50 Primary30 Response Response_Controls Sensitivity N3_Sensitivity Solver_Retry Investment_Off; do
  bash "$pkg/Run_Cases.sh" "$pkg/M22" "$root" "$delivery/config/$cfg.txt" "$delivery/inputs" 2
done
```

Work_Stage.patch は正式V1の研究複製に対する差分で、先行Workの routed ステージと適用後の全ファイルが一致した。複製から実行後にルートを変更する場合、実行済みケースは固有名を維持する。Slack_Patch.py は診断専用の別複製で使う。個別ドライバの終了コードと受理年、残差を確認する。Run_Cases.sh 自体の終了コードだけでケースの成功を判定しない。

Claudeの固定元は d47e0edbc5d2e85ae29d96f9c313032442d0ba11 の handoff/claude-v1-real-economy-structural-improvement-20261231/final。32点を取得し、同梱マニフェストとサイズ・SHA-256が一致した。Claudeの生CSV原本索引を取得済みだが、索引が指す生CSVはこの照合の対象外。

## 固定入力と集計

共通ベース入力は正式V1と同一。輸出入力はClaude先行研究の d47e0edbc5d2e85ae29d96f9c313032442d0ba11 にある handoff/claude-v1-upstream-financial-research-20261229/inputs の50年研究用ファイル。2055年度までは正式V1と実バイトで一致し、2056–2075年度は2055年度の実質輸出発注108.203410086を据え置く。実績への予測値ではない。輸出入力の最終年を起動前に確認する。初回に正式V1の30年入力を渡した長期ジョブは2056年度の入力欠落で停止したため、固定済み50年入力で起動し直した。元の停止ログも保持した。

```bash
python "$delivery/code/Analyze.py" "$delivery" "$claude_final" "$root" "$slack_root"
python "$delivery/code/Period_Check.py" "$root" "$delivery/data/Period_Raw_Checks.csv"
```

余剰診断は改善版ステージの別複製に Slack_Patch.py を適用して Slack.txt を実行する。通常の能力上限を1.4倍にした非採用試験。2026年度固定アンカーは年次の政策応答比較から除外。30年単独試験の終点2056年度はアンカーの翌年度から30期。正式V1の年次表の2026–2055年度（アンカーを含む30行）も比較表から参照できる。

Solver_Retry.txt は N3の50年ケースの数値解法の感度。Anderson履歴長だけを5から12に変更し、受理条件は同一。進捗表示を有効にしている。2045年度までの別計算対照を Response_Controls.txt に収録し、50年ケースと重なる年次を照合する。

Reference_Short.txt はアンカー後2027–2045年度の独立再実行。Reference.txt はCFC単独と長期比較の参照ジョブ。Sensitivity.txt のSQの投資単独ケースでは、Claudeの価格・輸出係数を使い、今回の投資反応だけを追加する。N3_Sensitivity.txt は同じ切り分けをN3で試す。価格・輸出ゼロのSQ感度は二係数を同時に変更する。
