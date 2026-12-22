# 再現

固定Work eea80393e199671787147d6182262f793e5a61ec、Claude b9510a66aa813e8c0ad336f3f3d3b08625bcfe74。各固定コミットをGitで取得し、当該納品ディレクトリで SHA256SUMS.txt を照合する。

```bash
python -B Code/Audit.py "$work/Results" "$claude/Results" "$out"
(cd "$claude" && python -B Code/tests_plan.py && python -B Code/tests_prev.py)
```

FCE人工試験には固定 bca49a89015decd995adf7d250bbac1562c6f1d7 の `Code/fce.py` と `fce_api.py` を使用。作業用ステージに先行外部金融の Finance.py、海外統合の NativeROW.py と ext_sector.py、金融法人部門分解の fin_sector.py をコピーする。Finance.py には先行海外統合とクロス主体の不連続診断の同名パッチをその順に適用する。NativeROW.py には不連続診断の同名パッチを適用する。次にこの納品の Finance.patch と NativeROW.patch を `patch --fuzz=0 -p1` で適用し、RowCashTrace.py を同じステージに置く。

```bash
PYTHONPATH="$stage:$fce/Code" python -B Code/Test_RowCashTrace.py "$out/Controlled_FCE_30_Years.csv"
```

前回の期中実行ステージへ接続する場合は同じ2パッチと Intraperiod.patch を適用し、`SPE_ROW_CASH_TRACE=1 SPE_TIMING_TRACE=1` で既存の期中記録を有効にする。受諾時のみ Intraperiod_Accepted.csv に追加列を出す。経済規則は同じ。未設定時は既定OFF。

保全は空bareへの固定納品コミット取得後、`python -B Code/Verify_Custody.py BARE COMMIT PREFIX DELIVERY` で全ファイルの集合・サイズ・SHA-256を照合する。
