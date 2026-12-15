# B9 再現手順

Python 3.11以降とGitを用いる。指定成果CommitをチェックアウトしたSPEのルートで実行する。固定入力はGitオブジェクトから取得するため、浅いクローンでは `Fixed_Inputs.json` の参照Commitと B3/B8 の実行依存を取得する。Pythonライブラリは下記の閲覧試験を除き標準ライブラリを使用する。

```sh
D=handoff/rp024-b9-integrated-full-series-20261216
python -B "$D/Run.py" --repo . --scratch /tmp/spe-b9-cache --out /tmp/spe-b9-a --family A
python -B "$D/Run.py" --repo . --scratch /tmp/spe-b9-cache --out /tmp/spe-b9-c --family C
python -B "$D/Build.py" --repo . --out "$D" --a /tmp/spe-b9-a --c /tmp/spe-b9-c
```

`Comparison.html` と同じフォルダに経路別の3個の `.js` を配置し、HTMLをブラウザで開く。閲覧にPython、外部通信、アカウントは不要。表示値はネイティブ実計算で生成した値。

表示検証には Chromium と Python の Playwright を使用する。

```sh
python -B "$D/Check_UI.py" "$D" --chromium /path/to/chromium
```

保全を独立検証する場合は、引渡し時の元ファイルと、別のGit作業領域にGitHubから取得した成果Commitを使用する。

```sh
python -B "$D/Verify.py" --repo /path/to/retrieved-repo --pin <成果Commit> --local "$D"
```

`Annual_B9_*.csv`、`B3_B9_Comparison_*.csv`、`Dynamics_Ledger_*.csv`、`Fiscal_*.csv` は経済経路ごとの分割原本。シミュレーション値の単位は、列名に率・指数・年・人数相当等を明示した列を除き兆円。五分位は既存代理の世帯当たり年額（円）。財政の債務列は各台帳定義に基づく条件付き経路。空欄は計算対象外または未到達。
