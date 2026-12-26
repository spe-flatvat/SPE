# 実行環境（本納品の計算）

| 項目 | 版 |
|---|---|
| OS | Linux 6.18（2 CPU） |
| Python | 3.13.18（`python -I -B`／ランナーは `-B`） |
| numpy | 2.5.3 |
| pandas | 3.0.5 |
| Node | 22.23.5（UI検査） |
| Google Chrome | 153.0.8010.12（UI検査、Playwright） |

M22固定パッケージの `requirements.txt` は numpy 2.3.5／pandas 2.2.3 を指定する。本納品はM24ahと同じく**異なる版**で実行した。新しい切替を外した9本がM24aj固定出力と一致することは `Results/Checks.csv` の C01 で確認した。指定版での再現は未実施。

固定依存のgitコミット一覧はM22固定パッケージの `Pins.txt`。
