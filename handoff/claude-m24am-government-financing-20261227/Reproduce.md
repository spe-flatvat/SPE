# 再現手順

前提：`Ledger/Environment.md` の版。M22固定パッケージ `handoff/chatgpt-m22-integrated-runtime-20261224/`。

1. `PKG/Setup.sh` で作業ディレクトリ ROOT を作る（M24akの `Reproduce.md` と同じ）。
2. `ROOT/stages/bank_cb` を本納品の `Runtime/bank_cb` に置き換える。
3. 本計算（90本。全件完走が期待値。2並列でおよそ1時間半）。

       bash Repro_Code/repro.sh PKG ROOT Config/Jobs.txt Config 2

4. 試験。

       python3 -I -B Tests/unit_defer.py ROOT/stages/bank_cb
       bash Repro_Code/repro.sh PKG ROOT Config/Jobs_Positive_Repayment.txt Config 2

   旧コードの失敗は、M24akの `Runtime/bank_cb` を置いた別のROOTで `Config/Jobs_Positive_Repayment_OldCode.txt` を実行する。
5. 集計と自己検査。OUT は `Config/Jobs.txt` を写し、`Data/` `Ledger/` `Results/` を作った空のフォルダ。

       python3 -I -B Code/analyze_am.py ROOT/runs OUT
       python3 -I -B Code/checks_am.py ROOT/runs OUT M24AK/Results/Raw_Run_Hashes.csv

   集計は `X_G*` のフォルダだけを読む（試験の `X_T_*` は読まない）。
6. `Results/Raw_Run_Hashes.csv` と照合する。

手順1からの新しい環境での通し実行は、今回していない。

## 条件の名前

`成長_危機_条件_政策`。成長 `G0`=0%、`GM`=−0.5%。危機 `PZ`=平時、`NA`=南海、`CP`=複合。条件 `CUR` 現行、`ARR` 未払反映、`R21` 旧比率、`NOC` 上限なし、`NOCA` 上限なし＋未払反映、`T29F` 29.584固定、`T29G` GDP連動、`STRESS` NOCA＋必要流動性2倍、`CURD` 現行＋F繰延、`IMP` NOCA＋F繰延、`IMPB` IMP＋繰延を先に執行、`CURDS` CURD＋危機停止。

## 年次CSVの列

`Data/Annual_Comparison.csv` はM24akの比較表と同じ指標名を使う（`real_gdp`、`household_cash_income`、`government_debt` など）。識別列は `run, growth, scenario, condition, policy` で、M24akの `variant` はない。`borrowing_need`・`above_frame`・`unabsorbed` は当年分だけで、未払の再要求分は `prior_unpaid_*` 列。比較画面は作り直していない。
