# 実行環境（本納品の計算）

| 項目 | 版 |
|---|---|
| OS | Linux 6.18（2 CPU） |
| Python | 3.13.18（`python -I -B`／ランナーは `-B`） |
| numpy | 2.5.3 |
| pandas | 3.0.5 |
| Node | 22.23.5（UI検査） |
| Google Chrome | 153.0.8010.12（UI検査、Playwright） |

M22固定パッケージの `requirements.txt` は numpy 2.3.5／pandas 2.2.3／scipy 1.17.0 を指定する。本納品の計算はこれと**異なる版**で実行した。この版で、全OFFの3ケースはM22/M24の固定基準と85ファイル全一致した（Checks A01–A03）。指定版での再現は試していない（ネットワーク導入が不可）。

固定依存のgitコミット一覧はパッケージの `Pins.txt`。取得元は `SPE_GIT_URL`（既定はGitHub）。
