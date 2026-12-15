# B6 再現と照合

Python、openpyxl、Gitを使用する。Chromiumの表示検証にはPlaywrightを使用する。固定SPE入力を取得できるリポジトリを指定する。

```sh
repo=/path/to/SPE
code="$repo/handoff/rp024-b6-capital-labor-capacity-20261215"
for mode in OFF ON CAPITAL HALF; do
  python -B "$code/Run.py" --repo "$repo" --scratch /path/to/cache --out "/path/to/b6-$mode" --mode "$mode"
done
python -B "$code/Build.py" --repo "$repo" --out "$code" --off /path/to/b6-OFF --on /path/to/b6-ON --capital /path/to/b6-CAPITAL --half /path/to/b6-HALF
python -B "$code/Check_UI.py" "$code" --chromium /path/to/chromium
```

各実行先は新規パスを指定する。OFFはB5 ON、ONはB6の差分資本と有効労働、CAPITALは差分資本のみ、HALFはB6の政策設備の未充足割当を半分にする。CAPITAL・HALFの対象はC／−0.5%平時の3施策。内部のVAT対照は代表系列数に含まない。

比較は Comparison.html を開く。CSVリンクを使う場合は Annual_Comparison.csv を同じディレクトリに置く。CSVの空欄はN/A。成果の固定コミットをGitHubから取得した別リポジトリで照合する。

```sh
python -B "$code/Verify.py" --repo /path/to/readback-repo --pin <成果物固定Commit> --local "$code"
```
