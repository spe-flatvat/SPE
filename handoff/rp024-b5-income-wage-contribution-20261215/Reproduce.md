# B5 再現と照合

Python、openpyxl、Gitを使用する。Chromiumで比較画面を検証する場合はPlaywrightを使用する。固定したSPE入力を取得できるリポジトリを指定する。

```sh
repo=/path/to/SPE
code="$repo/handoff/rp024-b5-income-wage-contribution-20261215"
for mode in OFF ON WAGE ALPHA1; do
  python -B "$code/Run.py" --repo "$repo" --scratch /path/to/cache --out "/path/to/b5-$mode" --mode "$mode"
done
python -B "$code/Build.py" --repo "$repo" --out "$code" --off /path/to/b5-OFF --on /path/to/b5-ON --wage /path/to/b5-WAGE --alpha /path/to/b5-ALPHA1
python -B "$code/Check_UI.py" "$code" --chromium /path/to/chromium
```

OFFはB4 ON、ONはB5の賃金形成と有効率固定の拠出を適用する。WAGEはB5の賃金形成にB4の共通負担を組み合わせ、ALPHA1はB5の賃金転嫁指数を1.0にする。WAGEとALPHA1はC／−0.5%平時3政策のみ。各実行先は新規パスを指定する。VAT対照用内部実行は代表系列の件数に含めない。

比較は Comparison.html を開く。CSVリンクを使う場合は同じディレクトリに Annual_Comparison.csv を置く。所得・拠出台帳は Income_Ledger.csv、段階差と係数感度は Sensitivity.csv に収録している。CSVの空欄はN/A。

成果固定コミットをGitHubから独立したリポジトリに取得し、次のコマンドで実バイトを照合する。

```sh
python -B "$code/Verify.py" --repo /path/to/readback-repo --pin <成果物固定Commit> --local "$code"
```
