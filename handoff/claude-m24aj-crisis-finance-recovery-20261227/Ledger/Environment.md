# 実行環境（本納品の計算）

| 項目 | 版 |
|---|---|
| OS | Linux 6.18（2 CPU） |
| Python | 3.13.18（`python -I -B`／ランナーは `-B`） |
| numpy | 2.5.3 |
| pandas | 3.0.5 |
| Node | 22.23.5（UI検査） |
| Google Chrome | 153.0.8010.12（UI検査、Playwright） |

M22固定パッケージの `requirements.txt` は numpy 2.3.5／pandas 2.2.3 を指定する。本納品はM24ahと同じく**異なる版**で実行した。全切替OFFの3ケースは、この版でM24ah固定出力の309ファイルと一致し、M24ai構成12本はM24ai固定出力の1,248ファイルと一致した（Checks C01–C03）。指定版での再現は未実施。

固定依存のgitコミット一覧はM22固定パッケージの `Pins.txt`。
