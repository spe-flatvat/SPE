# 再現手順

前提：M22固定パッケージ `handoff/chatgpt-m22-integrated-runtime-20261224/`、Python 3.13、pandas、openpyxl。

1. `PKG/Setup.sh` で作業ディレクトリ ROOT を作る。
2. `ROOT/stages/bank_cb` を本納品の `Runtime/bank_cb` に置き換える。
3. 保存先 STORE（消えない場所）を作り、まとめて実行する。1件終わるごとに保存するので、中断や再起動の後も同じ命令で続きから実行できる（ROOT が消えた場合は手順1・2をやり直す。保存済みのケースは再計算しない）。

       bash Repro_Code/run_batch.sh PKG ROOT . STORE 2

4. 集計・自己検査・前後比較。OUT は本フォルダの `Config/Jobs.txt` を写し、`Data/` `Ledger/` `Results/` を持つフォルダ。M24AN は M24an の納品フォルダ。

       python3 -I -B Code/analyze_ao.py aggregate STORE OUT
       python3 -I -B Code/checks_ao.py final STORE OUT M24AN/Results/Raw_Run_Hashes.csv
       python3 -I -B Code/compare_ao.py OUT M24AN
       python3 -I -B Code/build_tax_status.py OUT

5. 課税ベース表の再作成（`io2020.xlsx` は M24d の原本、SHA-256 `9bd0707cc33b868ac46714fa9d0d72bb9c4f1ca5356d6ca931da46c7c590884b`）。

       python3 -I -B Code/build_care_base.py io2020.xlsx Config/Common_Base_Input_IO2020_M24e.csv OUT.csv

6. `Results/Raw_Run_Hashes.csv` と照合する。

手順1からの新しい環境での通し実行（全件の再実行）は、今回していない。`Results/Completion_Ledger.csv` の時刻は保存ファイルの更新時刻（実行環境の時計）。

## 追加した切替

| 環境変数 | 値 | 内容 |
|---|---|---|
| `SPE_F_CARE_INKIND` | `ON`（既定OFF） | F：介護保険の現物給付に広基化の税と仕入控除を接続 |
| `SPE_CARE_INPUT_SHARE` | 0〜1（既定0） | 上の仕入控除比率（本工程 0.22470941） |
| `SPE_F_BROADEN_COMMON` | `…,CARE` を追加可 | 家計が払う介護・福祉・保育の区分。`CARE` 行を持つ課税ベース表が必要 |

`Common_Base_Input_IO2020_M24ao.csv` を使うと、SQ・N3 でも介護・福祉が標準課税から分離される。従来の M24e 表を使えば従来と同じ。

## ケース名

`成長_危機_条件_政策`。`G0`=0%、`GM`=−0.5%。`PZ`=平時、`CP`=複合。`CUR`=6.57%枠、`NOCA`=固定枠なし＋未払反映（比較本線）。条件の末尾 `V1`/`V2` は本書2.1、`CARE`=介護・福祉接続、`CD20`/`CSTAT`=N3法人20%の2つの読み方。
