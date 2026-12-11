# README_Run — 再現手順と成果物の構成

**固定入力**
- 検算対象: `9b687e8c56206df5f28eb7eb9b06651f74f46204`(`work/chatgpt-handoff`、`handoff/chatgpt-common-integrated-runner-20261211/`)。Stage_B の SHA256SUMS(122件)は検算時に実バイトと全件一致。
- 依頼: `385229a5071918921d5edf8d677f51f4b42384f6`。M20: `8641866a9012ed76ba093542a41b0cc4a2e6009c`。11/30基準: `cd441e1c24d79ebd0ea9eb718081bf201deeed68`。私の過去監査: `78572e9691dff59dedf901b4b3f4c7c598197099`、`addec5990b86b8180951de594f9c6f647bc65349`、`baff8cfa1d2863fd3c87a90c5c242acf0e929a19`。現行 main: `cd7034983ebf857f7f1b343e87b9d16bdaaef4a0`。
- 固定コード(Run.py など)は変更していない。

**環境**: Python 3、pandas 3、matplotlib 3.11.2、フォント Noto Sans CJK JP。実行は `python3 -I`。

**全工程(約10秒)**
```
mkdir -p /tmp/stageb && git -C <REPO> archive 9b687e8c56206df5f28eb7eb9b06651f74f46204 handoff/chatgpt-common-integrated-runner-20261211/Stage_B/Results | tar -x -C /tmp/stageb
sh Code/Run_All.sh <REPO> /tmp/stageb/handoff/chatgpt-common-integrated-runner-20261211/Stage_B/Results <この成果物ディレクトリ>
```
`<REPO>` は上記コミット(9b687e8c、8641866a、78572e96)を含む git チェックアウト。Run_All.sh は次を順に実行する: Aggregate(独立再集計)→ Sensitivity → M20_Compare → Verify_Integrated(38 PASS/0 FAIL/6 INFO)→ Figures → Report_Tables → Build_Reports → RP024_Items。

**限定再計算(収束診断。別実行)** — `Code/Diagnose_Nonconv.py` は固定 Run.py を無改変でロードし、`Model.run_group` のソースに診断出力1文を挿入したコピーで実行する。出力は `Results/_diag_*.json`、集約は `Results/Nonconvergence_Trace.csv`・`Convergence_Status.csv`・`Nonconvergence_Rerun_Comparison.csv`。
```
python3 -I Code/Diagnose_Nonconv.py <Run.py> <REPO> <scratch> <out.json> <condition> <path> <risk> [policy=F] [label=candidate] [ITER_MAX]
```
所要は1系列あたり数分(1実行 約1〜4分、2並列)。ログは `Logs/diag_*.log`。この工程は Run_All.sh に含めていない。

**再現性**: 別ディレクトリへ `Code/` をコピーしてクリーンに全工程を再実行し、`Results/`(Convergence/Rerun/Trace を除く)、`Figures/data/`、`RP024_Handoff.csv` が元の成果物とバイト一致することを確認した(`Logs/Run_All_clean_rerun.log`)。図(SVG/PNG)は `svg.hashsalt` 固定後に2回連続生成して同一バイトを確認した。

**構成**
- `Report.md` 総合報告書 / `Reports/01〜08` 8分冊 / `RP024_Handoff.md`・`.csv`
- `Results/` 独立集計・検算・比較・収束状況(CSV/JSON)、`Results/Report_Tables.md`(報告書の表の元)
- `Figures/` 図8点(SVG・PNG)、`Figures/data/` 元データ、`Figures/README_Figures.md`
- `Code/` 集計・検算・図表・報告書生成コード(`Code/ReportSrc/` は報告書本文の原稿)
- `Logs/` 実行ログ、`Manifest.csv`、`SHA256SUMS.txt`(この2つは自身を列挙しない)

**限界**: 報告書の本文の数値は、原則として `Report_Tables.md` の自動生成表に拠る。本文中の文章に手で書いた数値(および分冊02の現金内訳表)は CSV から転記したもので、再生成時には本文原稿(`Code/ReportSrc/`)の更新が必要。
