# 再現

企業利益固定納品 `881cee6759ed9384999b0abbebd73f90c7ef9c95` の Reproduce.md の1〜3で、作業ルート下に同納品を `delivery` として置き、固定入力を取得して `workspace` と `stages/enterprise` を構成する。下記の `D` は本ディレクトリの絶対パス。

```sh
cp -R stages/enterprise stages/audited
patch --batch --forward -d stages/audited -p0 < "$D/Code/AgentYear_Trace.patch"
bash "$D/Code/Run_Audited.sh" "$PWD" CONTROL runs/CONTROL
bash "$D/Code/Run_Audited.sh" "$PWD" CONTROL runs/CONTROL_REPEAT
python3 "$D/Code/Audit_Stocks.py" runs/CONTROL FIN_Control_Stocks.csv
python3 -B "$D/Code/Check_Credit_Contract.py" "$D/Code" --candidate
(cd "$D" && sha256sum -c SHA256SUMS.txt)
```

修正候補にはClaude固定納品のベクタ5件を適用した。元の固定コードの試験41件は固定Data・Resultsと固定先行ONを使い、結果を別ディレクトリに出力した。元のテストスクリプトの概要表示はINFOもFAIL件数に算入する。個別判定列はPASS 40、INFO 1、FAIL 0。

Manifest.csv は自身と SHA256SUMS.txt を除外する。SHA256SUMS.txt は自身のみ除外する。納品コミットに対する事後照合は目録2件自身も対象とする。
