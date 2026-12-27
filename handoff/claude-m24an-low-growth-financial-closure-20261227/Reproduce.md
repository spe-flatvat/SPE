# 再現手順

前提：`Ledger/Environment.md` の版。M22固定パッケージ `handoff/chatgpt-m22-integrated-runtime-20261224/`。

1. `PKG/Setup.sh` で作業ディレクトリ ROOT を作る（M24akの `Reproduce.md` と同じ）。
2. `ROOT/stages/bank_cb` を本納品の `Runtime/bank_cb` に置き換える。
3. 空の保存先 STORE を作り、まとめて実行する。1件終わるごとに表と検査値を STORE に保存するので、中断しても同じ命令で続きから実行できる。

       bash Repro_Code/run_batch.sh PKG ROOT . STORE 2

4. 集計と自己検査。OUT は `Config/Jobs.txt` を写し、`Data/` `Ledger/` `Results/` を作った空のフォルダ。

       python3 -I -B Code/analyze_an.py aggregate STORE OUT
       python3 -I -B Code/checks_an.py final STORE OUT M24AM/Results/Raw_Run_Hashes.csv

5. 原因追跡（スイッチOFFの−0.5%ケースの生CSVが必要）。

       python3 -I -B Code/trace_an.py ROOT/runs OUT

6. `Results/Raw_Run_Hashes.csv` と照合する。

手順1からの新しい環境での通し実行は、今回していない。

## 追加した切替（どちらも既定OFF）

| 環境変数 | 値 | 内容 |
|---|---|---|
| `SPE_FIN_CASH` | `OWN` | 金融部門も他部門と同じ按分清算に入れる |
| `SPE_NFC_PRINCIPAL` | `OPENING_CASH` | 企業の元本返済を、清算前の手元資金までに限る |

## ケース名

`成長_危機_条件_政策`。成長 `G0`=0%、`GM`=−0.5%。危機 `PZ`=平時、`NA`=南海、`CP`=複合。条件の名前はM24amと同じ（`CUR` 現行、`NOCA` 上限なし＋未払反映 など）。条件名の末尾 `V1` は `SPE_FIN_CASH=OWN`、`V2` はそれに加え `SPE_NFC_PRINCIPAL=OPENING_CASH`。
