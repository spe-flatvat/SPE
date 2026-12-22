# 再現手順

固定Work 4401e17397e0ff8a869c5cf0cde24594451d68ea の Reproduce.md に従い、既存の期中観測・複数収束・資本診断を適用済みのステージを用意する。固定Workの Run_Observed.sh を実行し、その runs を先行Work再実行として使用する。

同じステージを別の実行先に複製し、Code/AgentYear.patch を stages/bank_cb へ patch --fuzz=0 -p1 で適用する。同じ場所に Code/ExternalFinance.py と Code/expect.py をコピーする。Code/Run.sh に実行ルート、固定投資財価格Sources、固定銀行利息納品、次表の引数を順に渡す。

| 政策 | 税 | 実行名 | 初期倍率 | 観測 |
| --- | --- | --- | ---: | ---: |
| SQ | COMMON | EF_SQ | 1 | 1 |
| F | COMMON | EF_F | 1 | 1 |
| N3 | COMMON | EF_N3 | 1 | 1 |
| N3 | BOTH | EF_BOTH | 1 | 1 |
| N3 | BOTH | EF_BOTH_REPEAT | 1 | 1 |
| N3 | BOTH | EF_BOTH_OFF | 1 | 0 |
| N3 | BOTH | EF_BOTH_08 | .8 | 1 |
| N3 | BOTH | EF_BOTH_09 | .9 | 1 |

Code/Test_ExternalFinance.py を実行する。Code/Collect.py に新規 runs、先行Work再実行 runs、固定Work Results、出力先を渡す。Code/Build_HTML.py に固定Workの比較HTML、収集済み Annual.csv、出力HTMLを渡す。期中観測の Test_HTML.py で出力HTMLを試験する。

人工診断は固定Claudeの Reproduce.md に従い、固定入力を照合し、既存試験と analyze.py を実行する。保全は空bareへ当該コミットを取得し、先行Workの Verify_Custody.py に bare、commit、prefix、納品ディレクトリを渡す。
