# 固定実行手順

正式v7.0 d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74 の固定ランナー環境、CAND f84a94ef9c45144893dc8e9f65a509d9e53315b2、CAL be3c7c9cf9070a9fccf06a963e5021da6f9e5046 のWork成果を使用する。

先行CALの組立済みステージを複製し、HS 246be8c8083c49f32e536e84c64ad5be2b1a6e26 の apply_m25f.py と M25E.py を適用する。SP c77d209bc1ff56d109cbda071a2091bc7f72fa8d の処理を含む固定DF b37a1c501dbd2e2af0c27acedc6cfda52ad08c50 の apply_m25g.py・M25G.py、apply_m25h.py・M25H.py を順に1回ずつ適用。最後の差分は stage_i042.diff の逆向きdry-runで確認した。

Run_DF.sh は固定ランナーの実行ルートを新規構築する。実行済みルートには重ねて適用しない。Executed.txt は固定 jobs_D・E のDF/DFC行。OFF_Jobs.txt はSPとHSの代表OFF比較。Python 3.12.16、NumPy 2.3.5、pandas 2.2.3、SciPy 1.17.0、各演算ライブラリ1スレッド。Trace_GDP.py と Verify_DF.py は m25final 内から実行する。

HSの同一環境対照は先行CALの組立済みステージを別ルートへ複製し、apply_m25f.pyだけを適用。同じ環境変数・ランナーでHS_Control_Jobs.txtを実行する。DFのOFF実行との直接CSVのサイズ・SHA-256照合はHS_Control_Identity.csv。固定DF元の受理区間との確認には、Trace_GDP.pyで入力のハッシュを確認し、Compare_F_Prefix.pyを実行する。
