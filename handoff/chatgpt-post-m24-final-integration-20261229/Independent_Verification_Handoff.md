# 独立検算引継ぎ

依頼 4a6c5e14ed24b03307246f9a5e85dcbf6d167623、Owner裁定 43a59ed2e2084f31317cb67b910c328463224aea、先行独立検算 2f3afd9b6d1a6975cf7cbd9b62c213b7c39680ba。
Claude固定ランタイム 990f3906b00ad9e8817e0d922f7f8b4aa6f7ae16 の Runtime/bank_cb に Code/Retained_Collateral.patch を適用する。
M22 Setup後の stages/bank_cb に設置し、M24at固定入力を使う。Code/run.sh にはM22パッケージ、Setup先、ケース設定、M24at Config、並列数を渡す。
Python 3.12.16、NumPy 2.3.5、pandas 2.2.3、SciPy 1.17.0、BLAS/OpenMP各1スレッド。

M22パッケージは 9a96881749a195dc739e938c9da17b8ba026c015。M24at入力・ケースランナー・B0比較原本は 9266075115c45552bc2f370f5f7e429e30007606。公開固定環境は 41c9527c85c7afd6355f8e0b524db9d84d7c0643。B0比較対象は Config/Main.txt に対応する24ケース。政府需要感度は先行独立検算の Raw/ABC_GM_CP_P_{SQ,F,N3}。

1. 固定納品Commitを新規取得し、SHA256SUMSとManifest.csvのサイズ・ハッシュを照合する。
2. Code/run.sh を対象ケースで実行し、Code/stage_results.sh で個別原本を集める。既存ランディレクトリがある場合は新しいSetup先を使う。
3. Code/checks.py に M24at原本ディレクトリ、納品ディレクトリ、空の検査作業先を渡す。Code/audit.py に M24at Raw、今回 Raw、納品ディレクトリ、先行独立検算 Raw を渡す。
4. Code/quality.py に納品ディレクトリを渡して残差、C13Y、会計を確認する。旧C13は別掲とする。
5. Code/summarize.py に納品ディレクトリ、M24at Raw、先行独立検算 Raw を渡して比較出力を生成する。2026年は共通起点で、詳細フローは2027年から記録される。
6. 民間向けCの開示には、担保適格額の控除項目、期末保有限度、貸借対称、翌年元利、代替による国債引受を含める。政府需要込み感度は先行ランタイムの集約担保処理であることも記録する。

本実装者による検査は自己検査。独立検算担当は固定原本を自ら取得し、再計算・照合結果を別途記録する。
