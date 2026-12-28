# 段階Bの再現

固定依頼書 `47106292642f68841804c84a4eab86f5d8ca7b78`。候補本体 `6d2253af10a713874624885e3d1b739a45c0f130`。Claude事後保全記録 `572e9cbda158e93634116b69d51425a9e6fc524c`。Claudeが報告した9,573件の自己照合と、今回が取得して実バイト照合した範囲は別である。

作業ルートの `spe` に固定Gitオブジェクトを取得。 `d-fixed` に現行B0固定版 `41c9527c85c7afd6355f8e0b524db9d84d7c0643` のM22実行パッケージ、 `9266075115c45552bc2f370f5f7e429e30007606` のM24at Config・Repro_Code、D候補のRuntime・Config・Code・Manifestを元パスどおりに展開する。 `d-calc` は固定M22のSetup.shで作成する。先行Work C系列の `d67fc2ee35f78cb3551b3b415899b5f6b5f13043` から比較年次・OFF照合・Manifestを取得する。

`d-stage-b/Run_Focused.sh` は固定設定から12件を抽出し、公開固定環境で再現スクリプトを実行する。 `Collect_D.py`、 `Audit_B0_Causal.py`、 `Audit_D.py`、 `Audit_Solver_D.py`、 `Compare_D.py` で採取と独立検査を再現できる。 `D_Raw_Hashes.csv` のGITHUBは格納した原本、WORKSPACE_ONLYは実行環境に残した原本。STOP・欠損は補間しない。

B0の固定原本24件と、公開固定環境で既に独立検算済みのB0/C2は明示した系列を再利用。EO24件とEOH・EL・E2の一部はClaude別環境（Python 3.13.18、NumPy 2.5.3、pandas 3.0.5、SciPy 1.18.1）の固定生CSVから今回独立再集計した。Workの重点実行とは別系列。
