# B4 再現

Python、openpyxl、Gitを使用。リポジトリから固定入力を取得できる状態で、実行先には新規ディレクトリを指定する。B3 BASEとB1の暫定税率列を使用する。

```sh
repo=/path/to/SPE
code="$repo/handoff/rp024-b4-social-security-transmission-20261215"
python -B "$code/Run.py" --repo "$repo" --scratch /path/to/cache --out /path/to/off --mode OFF
python -B "$code/Run.py" --repo "$repo" --scratch /path/to/cache --out /path/to/on --mode ON
python -B "$code/Build.py" --repo "$repo" --off /path/to/off --on /path/to/on --out "$code"
python -B "$code/Check_UI.py" "$code" --chromium /path/to/chromium
```

C／−0.5%の平時・複合危機とC／+1%の平時を、SQ／F／N3で2026〜2055年について計算する。実行オプション `HOUSEHOLD` は家計負担、`EMPLOYER` は家計負担と雇主負担の投資反応、`ON` は現金年金・介護サービスを含む。HOUSEHOLDとEMPLOYERはC／−0.5%平時のみ。Run.pyの --mode を変えて各新規パスに実行し、Build.pyの --household と --employer に両出力パスを渡すと段階比較を生成する。比較UIは `Comparison.html` を開く。配布先でCSVリンクをたどる場合は `Annual_Comparison.csv` を同じフォルダに置く。

保存先取得は別のGitリポジトリで実施し、GitHubから取得した固定コミットを指定する。

```sh
python -B "$code/Verify.py" --repo /path/to/fresh-repo --pin <成果物固定Commit> --local "$code"
```

Manifest.csvは同梱原本のバイト数とSHA-256を収録。照合コマンドはManifest.csv自体のバイト数とSHA-256も出力する。
