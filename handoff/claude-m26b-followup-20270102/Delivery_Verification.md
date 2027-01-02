# M-26b補完 固定Commit照合記録

- 納品Commit: `465fbd517bff2fd16551eb8dbf2d7b14c3ed68f2`(親 `f795f8aff69d1dbe6c28c7139b605ea55f7b98f6`、追加のみ)
- 方法: `work/claude-handoff` を新しく取得し直し、`python3 code/verify.py` で実バイトを照合
- 納品ファイル: 2,296件、154,855,606バイト。不一致0、欠落0、余分0
- 固定参照: 1,581件。不一致0
- 生CSVの索引: 3,345行。納品内保存分の不一致0
- このファイルは照合後に追加したもので、`Manifest_SHA256.csv` には含みません。
- 自己検査です。独立検算と正式環境での実行は含みません。

## Report.mdの数値の補足

相殺の中立性で記した実質GDPの年次差「最大0.006」は上限の表記です。実測の最大は、NETCUR−対照が0.0023、候補−SAIDXが0.0052(兆円)です(`results/Neutrality.csv`)。
