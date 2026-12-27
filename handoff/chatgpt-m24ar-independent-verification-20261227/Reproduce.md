# M24ar 独立実計算の再現手順

Git原本は `spe-flatvat/SPE`。依頼書は `ffdef17753e5117a3448923186879b7f7dac1916`、M24arの固定実行コードと入力は `f3bdfe37b500424b39c769cb84410a768531dd45`、M22実行入口は `9a96881749a195dc739e938c9da17b8ba026c015`。依存原本の実バイトを `Fixed_Dependencies.csv` に記録した。

既存の検算出力を再利用する場合は、同一条件・入力・ソフトウェア環境であることを確認する。実行途中の同じケースは `runtime/runs/X_<case>` 以下と各ログに保持される。再試行が必要なら旧ケースのディレクトリとログを別名で退避し、対象行だけのジョブファイルで実行する。既存の正常完走ケースを再実行する必要はない。

```bash
set -euo pipefail
mkdir -p fixed
D=handoff/claude-m24ar-final-comparison-20261227
P=handoff/chatgpt-m22-integrated-runtime-20261224
git archive f3bdfe37b500424b39c769cb84410a768531dd45 "$D" | tar -x -C fixed
git archive 9a96881749a195dc739e938c9da17b8ba026c015 "$P" | tar -x -C fixed
(cd "fixed/$D" && sha256sum -c SHA256SUMS && sha256sum -c Results/Frozen_Code_Inputs_SHA256.txt)
bash "fixed/$P/Setup.sh" "$PWD/runtime" > Setup.log 2>&1
mv runtime/stages/bank_cb runtime/stages/bank_cb_m22
cp -a "fixed/$D/Runtime/bank_cb" runtime/stages/bank_cb
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1

# Set E to the independent verification delivery folder.
bash "fixed/$D/Repro_Code/repro.sh" "fixed/$P" runtime "$E/Mainline_Jobs.txt" "fixed/$D/Config" 6
python "$E/Verify.py" "fixed/$D" runtime/runs results/cases
python "$E/Verify_UI.py" "fixed/$D"
node "$E/Verify_UI_Render.js" "fixed/$D/UI/Comparison_M24ar.html"
```

固定依頼通り2026年を初期年、2027〜2055年をフロー検算期間とした。ケース集計の丸め判定は公表用CSVの有効数字10桁を考慮した独立比較。会計式の許容差は項目別に `Checks.csv` に記録した。前後比較はM24aqの固定ジョブからN55等の条件を保ち、`SPE_WEDGE_SOLVER=ENDPOINT` の有無だけを切り替えた。OFF回帰比較では、M24ar固定コミットのツリー内にあるM24ap原本 `handoff/claude-m24ap-social-insurance-comparison-20261227/Results/Raw_Run_Hashes.csv` を使用した。

ケース別 `Volume_Measure_Annual.csv`、`Credit_Annual.csv`、存在する場合の `principal_sequence.csv` は選択した独立生出力原本。未格納の生出力は同じジョブ条件で再生成できる。Claude側の未格納生出力と今回の独立生出力の出所を区別する。期待ハッシュと不一致の出力について、今回の成果原本としての引渡し同一性は `Manifest.csv` と `SHA256SUMS` で検証する。
