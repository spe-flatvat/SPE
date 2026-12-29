# 再現手順

正式main固定 5b03c4e0ce8d91f8cb943c479c719f6fe1f8e1f1 をチェックアウトする。Python 3.12.16、NumPy 2.3.5、pandas 2.2.3、SciPy 1.17.0。以下の delivery は納品ディレクトリ、root は新規実行先の絶対パス。

```bash
pkg="$PWD/engine/m24_v1"
bash "$pkg/run.sh" setup "$root"
patch --batch -d "$root/stages/bank_cb" -p1 < "$delivery/Code/Research.patch"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for variant in K2 CURRENT RETAIN50 IRR2 NOFAC; do
  bash "$pkg/Run_Cases.sh" "$pkg/M22" "$root" "$delivery/Config/$variant.txt" "$pkg/Inputs" 3
done
python "$delivery/Code/Compare.py" "$fixed_raw" "$fixed_custody_ledger" "$new_analysis_dir" --runs "$root/runs"
```

fixed_raw は b89f420 の最終統合 Raw とし、重点3件の全CSVと残り27件の Kernel_ON_Annual、Volume_Measure_Annual、Credit_Annual を用いる。fixed_custody_ledger は f1520fc の保全 Verification_Ledger.csv。出力先は新規ディレクトリを指定する。2026年は共通起点で、終端残差は2027–2055年を検証する。
