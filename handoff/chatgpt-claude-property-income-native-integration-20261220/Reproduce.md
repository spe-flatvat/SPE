# 再現

依頼 f566dd7、先行 79bda945、Claude 05f330ad から個別原本を取得する。入力の完全なCommit・パス・SHA-256・サイズは Data/Verified_Inputs.csv を参照。Code/VerifySources.py は作業領域の固定Gitオブジェクトと取得済み原本を照合する。

1. 先行納品までの同じM21私有ステージと入力を先行の再現手順で展開する。作業ディレクトリ名は Code/Run.sh と Code/VerifySources.py に記載。
2. `bash Code/Stage.sh PRIOR_STAGE DELIVERY native-work/stage`。PRIOR_STAGEは79bda945時点のステージ、DELIVERYは本納品のルート。
3. `fiscal-work` を作業ディレクトリとし、`bash ../native-work/delivery/Code/Run.sh JOINT ../native-work/run-JOINT`。CAP、HOLDER、LOWも同様。再実行はJOINTを指定し出力を `../native-work/run-REPEAT` とする。
4. 作業領域のルートで `python3 -B native-work/delivery/Code/Audit.py native-work native-work/delivery/Results` を実行する。収束閾値は既存の所得・需要・資金残差1e-8兆円、価格1e-12。Claude既存式再現は1e-9。数値の比較許容差を実行後に緩めていない。
5. Claude原本の人工試験は `python3 -I -B Code/test_ext.py BASELINE/Data Results/Functional_Tests.csv`。契約ベクタは `python3 -I -B Code/check_vectors.py Data BASELINE/Data`。独立決済試験は `SPE_FCE_ROOT`、`SPE_ASSET_TABLE`、`PYTHONPATH=STAGE` を設定して `python3 -B Code/TestSettlement.py`。

SHA256SUMS.txtは自己参照を除く。Manifest.csvはManifest.csv自身とSHA256SUMS.txtを除く。納品後の保全照合では両目録も個別原本として直接比較する。
