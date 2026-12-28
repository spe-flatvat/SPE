# 独立実行経路と原本の範囲

- Claude照合記録 2b1503947a3eb95e8ba1285eb71396b23c3f2d5f と現行公開基準 41c9527c85c7afd6355f8e0b524db9d84d7c0643 を固定。
- M22の固定準備入口 9a96881749a195dc739e938c9da17b8ba026c015、M24atの Repro_Code/repro.sh と Config を使用。診断本線の Runtime/bank_cb は統合候補固定 0ca39fd43afc754a5c7005838d0e7d1d342685ce。Origin_Trees.jsonl でディレクトリツリーを固定版と照合した。
- Python 3.12.16／NumPy 2.3.5／pandas 2.2.3／SciPy 1.17.0。OPENBLAS_NUM_THREADS=1、OMP_NUM_THREADS=1、MKL_NUM_THREADS=1。
- 固定M22パッケージの Setup.sh を別ルートに実行し、候補ランタイムを stages/bank_cb に配置。Jobs.txt の行そのものを実行。起動は `bash "$AT/Repro_Code/repro.sh" "$PKG" "$ROOT" Jobs.txt "$AT/Config" 5`。停止した場合のログと部分生出力は保持する。
- Diagnostic_Seed.diff は独立診断用ルートだけに適用。2047年評価の初期値の家計と企業現金の2座標に＋0.05／−0.05を加える。環境変数なしの診断OFFと、候補原本の同ケースを照合する。方程式、受入閾値、上限は共通。
- Raw/ は新規の信用・数量価格・企業所得・政府現金とソルバーログの個別原本。全独立CSVは実行環境の post-run/runs および post-diag/runs にケース単位で保持。Git未格納のCSVは固定ジョブから再生成可能。既存固定別環境の直接参照は別集計で扱う。

参考記事§4に倣い、上級案内とノートブックは「固定原本を準備 → ケースを選び実行 → CSV・グラフを確認 → 独自条件」の順にした。
