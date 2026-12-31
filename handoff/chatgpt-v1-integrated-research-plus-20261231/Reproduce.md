# 再現手順

Python 3.12.16、NumPy 2.3.5、pandas 2.2.3、SciPy 1.17.0。正式V1は `5b03c4e0ce8d91f8cb943c479c719f6fe1f8e1f1` の `engine/m24_v1`。入力は `f0aac312cfef9bd18917c1fc031fc4a0a6fb1a8a` の `handoff/chatgpt-v1-demand-investment-calibration-20261231/inputs`。変数には絶対パスを指定する。

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
bash "$pkg/run.sh" setup "$runtime"
patch --batch --forward --fuzz=0 -d "$runtime/stages/bank_cb" -p1 < "$delivery/code/Integrated.patch"
bash "$pkg/Run_Cases.sh" "$pkg/M22" "$runtime" "$delivery/config/Representative.txt" "$inputs" 2
```

実行ルートには固定依存キャッシュに加え、並列ケースごとの一時作業領域が必要。個別ドライバの終了値と受理最終年を確認する。2026年度は固定アンカー。30実行期は2027–2056年度。長期は2026–2075年度の50行で、実行は49期。
