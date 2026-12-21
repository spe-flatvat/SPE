# 再現

固定の医療控除統合 `abc6e030ae7a0d40fea0dc307afb63f356dcf345` の再現手順で、医療控除パッチ適用済みの `stages/bank_cb` と同じ実行ルート、入力、作業ツリーを用意する。元の出力ディレクトリと分け、新しい作業ルートに配置する。既存の法人税診断を切った対照には、この医療控除統合の46%実計算CSV一式を用いる。

```bash
bundle=/absolute/path/to/delivery
stage_root=/absolute/path/to/new/run/root
patch --fuzz=0 -d "$stage_root/stages/bank_cb" -p1 < "$bundle/Code/AgentYear.patch"
cp "$bundle/Code/"{CorporateTax,corp_f}.py "$stage_root/stages/bank_cb/"
cp "$bundle/Code/"Run*.sh "$stage_root/"
mkdir -p "$stage_root/Code"
cp "$bundle/Code/Fixed_Tax_Diagnostic.csv" "$stage_root/Code/"
bash "$stage_root/Run_All.sh"
```

`Collect.py` は固定Work `d3fd482f7bd181df47cfd2523dcc5b47cea7aef5` の教育・不動産納品ディレクトリ配下の `Results` を比較元に使う。OFFの実バイト照合では第4引数に医療控除46%（MAIN）の出力ディレクトリを渡す。

```bash
python "$bundle/Code/Collect.py" "$stage_root/runs" /path/to/fixed/Results /path/to/new/Results /path/to/fixed-medical-main
(cd "$bundle" && sha256sum -c SHA256SUMS.txt)
```

Claude固定 `157798b1577a32217926b9652a18e01528a10dd3` の配布ディレクトリで `sha256sum -c SHA256SUMS.txt` と `python Code/tests.py` を実行する。受領時のハッシュ照合はファイル集合・サイズと合わせて本納品について固定コミットから確認する。
