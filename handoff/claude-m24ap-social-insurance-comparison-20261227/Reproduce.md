# 再現手順

前提：M22固定パッケージ `handoff/chatgpt-m22-integrated-runtime-20261224/`、Python 3.13、pandas、openpyxl。

1. `PKG/Setup.sh` で作業ディレクトリ ROOT を作る。
2. `ROOT/stages/bank_cb` を本納品の `Runtime/bank_cb` に置き換える。
3. 消えない保存先 STORE を作り、まとめて実行する。1件ごとに保存するので、中断後は同じ命令で続きから実行できる。

       bash Repro_Code/run_batch.sh PKG ROOT . STORE 2

4. 集計と自己検査。OUT は本フォルダの `Config/` を写し、`Data/` `Ledger/` `Results/` を持つフォルダ。M24AN は M24an の納品フォルダ。

       python3 -I -B Code/analyze_ap.py aggregate STORE OUT
       python3 -I -B Code/checks_ap.py final STORE OUT M24AN/Results/Raw_Run_Hashes.csv

5. `Results/Raw_Run_Hashes.csv` と照合する。

実行は102件、1件あたり約70〜120秒（2並列）。元の出力は集計後に削除したので、本納品には生出力を含まない（ハッシュは保存）。`Data/Evidence_and_Sensitivity.csv` は手で作った根拠表で、上の手順では作らない。

## 追加した切替（すべて既定OFF）

| 環境変数 | 値 | 内容 |
|---|---|---|
| `SPE_SS_BRIDGE_BOND` | `TEMP` | 一時的不足のつなぎ国債 |
| `SPE_SS_BOND_CAP_MONTHS` | 数値（既定3） | 上限（前年支出の月数） |
| `SPE_SS_RESERVE_FUND` | `IDENTIFIED` | 医療・介護の積立金・基金の取崩し |
| `SPE_SS_RESERVE_FORM` | `DEPOSIT` | 感度：資産売却の資金余力の上限を外す |
| `SPE_SS_REVISION_SCOPE` | `STRUCTURAL` | 改定を構造的不足の制度に限る（S5） |

## ケース名

`成長_危機_条件_政策`。`G0`=0%、`GM`=−0.5%。`PZ`=平時、`NA`=南海、`CP`=複合。条件は本書第1章と第6章（`OFF`=M24anと同じFの行、`FACC`=ACCRUAL、`S3L`=上限12か月、`W`=雇用主負担を企業、`D`=預金形態）。
