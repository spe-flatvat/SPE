# B8 再現と照合

Python、openpyxl、Gitを使用する。Chromiumの表示検証にはPlaywrightを使用する。固定SPE入力を取得できるリポジトリと新規の出力パスを指定する。

```sh
repo=/path/to/SPE
code="$repo/handoff/rp024-b8-economic-fiscal-resilience-20261215"
for mode in OFF ON ECON HALF; do
  python -B "$code/Run.py" --repo "$repo" --scratch /path/to/cache --out "/path/to/b8-$mode" --mode "$mode"
done
python -B "$code/Build.py" --repo "$repo" --out "$code" --off /path/to/b8-OFF --on /path/to/b8-ON --econ /path/to/b8-ECON --half /path/to/b8-HALF
python -B "$code/Check_UI.py" "$code" --chromium /path/to/chromium
```

OFFはB7 ON。ECONは前年の供給余力による資材アクセス接続のみ。ONはECONに実復旧残高に基づくREGIME切替を追加。HALFはONの競合資材割合を20%から10%にする。ECONとHALFはC／−0.5%の平時・複合各3政策で実行する。内部VAT対照は系列数に含めない。

Comparison.html はブラウザーで開く。年次CSVのリンクを使う場合は Annual_Comparison.csv を同じディレクトリに置く。CSVの空欄はN/A。Recovery_Ledger.csv の単独制約値は当年状態での診断。フルモデルの独立再計算とは区別する。

成果固定コミットをGitHubから独立したリポジトリに取得し、原本と照合する。

```sh
python -B "$code/Verify.py" --repo /path/to/readback-repo --pin <成果物固定Commit> --local "$code"
```
