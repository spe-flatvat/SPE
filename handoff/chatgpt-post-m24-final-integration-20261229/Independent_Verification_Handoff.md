# 独立検算引継ぎ

依頼 4a6c5e14ed24b03307246f9a5e85dcbf6d167623、Owner裁定 43a59ed2e2084f31317cb67b910c328463224aea、先行独立検算 2f3afd9b6d1a6975cf7cbd9b62c213b7c39680ba。
Claude固定ランタイム 990f3906b00ad9e8817e0d922f7f8b4aa6f7ae16 の Runtime/bank_cb に Code/Retained_Collateral.patch を適用する。
M22 Setup後の stages/bank_cb に設置し、M24at固定入力を使う。Code/run.sh にはM22パッケージ、Setup先、ケース設定、M24at Config、並列数を渡す。
Python 3.12.16、NumPy 2.3.5、pandas 2.2.3、SciPy 1.17.0、BLAS/OpenMP各1スレッド。
