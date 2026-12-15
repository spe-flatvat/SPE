# B7 再現と照合

Python、openpyxl、Gitを使用する。Chromiumの表示検証にはPlaywrightを使用する。固定SPE入力を取得できるリポジトリと新規の出力パスを指定する。

```sh
repo=/path/to/SPE
code="$repo/handoff/rp024-b7-price-nominal-real-gdp-20261215"
for mode in OFF ON DEMAND LOW; do
  python -B "$code/Run.py" --repo "$repo" --scratch /path/to/cache --out "/path/to/b7-$mode" --mode "$mode"
done
python -B "$code/Build.py" --repo "$repo" --out "$code" --off /path/to/b7-OFF --on /path/to/b7-ON --demand /path/to/b7-DEMAND --low /path/to/b7-LOW
python -B "$code/Check_UI.py" "$code" --chromium /path/to/chromium
```

OFFはB6 ON、ONはB7の需給・費用・賃金改定ラグ、DEMANDは費用係数ゼロ、LOWは需給係数0.05。DEMANDとLOWはC／−0.5%平時3政策で実行する。VAT対照の内部実行を代表系列数から除く。

Comparison.html はブラウザーで開く。年次CSVリンクを使う場合は Annual_Comparison.csv を同じディレクトリに置く。CSVの空欄はN/A。Price_Ledger.csv の価格寄与は自然対数の前年差であり、前年比のパーセント値は Annual_Comparison.csv に分けている。

成果固定コミットをGitHubから独立したリポジトリに取得して、原本と照合する。

```sh
python -B "$code/Verify.py" --repo /path/to/readback-repo --pin <成果物固定Commit> --local "$code"
```
