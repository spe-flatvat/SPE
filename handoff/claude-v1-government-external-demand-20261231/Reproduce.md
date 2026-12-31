# 再現手順と Business Work との統合

## 再現

1. 固定M22パッケージで作る実行ROOTに、前回版の `stages/bank_cb` を置く（前回納品の手順どおり）。
2. `code/ExternalGov.py` を `stages/bank_cb/` に追加する。
3. `code/AgentYear.diff` と `code/StructPrice.diff` を適用する（`patch -p` でパスを合わせる）。
4. `settings/World_Growth_GS2022.csv` をROOTの入力に置き、`settings/jobs/*.txt` のパスを合わせる。
5. `Run_Cases.sh <PKG> <ROOT> <jobs> <inputs_ext> 2` を実行する。
6. `code/analyze.py`、`code/build2.py` で集計と比較HTMLを作る。パスは作業環境に合わせて直す。

jobの対応：a〜f は本計算、g・g2・t2 は収支為替、r は2055年度までの別計算、l・l55 は資本財価格の診断です。l は中断したため、結果は l55 を使います。

## Work との統合

- 追加はすべて独立のモジュールと環境変数です。未指定なら前回版と一致します。
- Work の較正は `SPE_STRUCT_PRICE`、`SPE_STRUCT_EXPORT_ELAST`、`SPE_IMPORT_ELAST` の上書きで併用できます。
- `SPE_STRUCT_EXPORT_ELAST`（相対価格）と `SPE_XD_ETA`（海外所得）は別の係数です。Workの推定式に外需調整が含まれる場合は、二重に数えないよう ETA と SHARE を置き直してください。
- 統合の前に、資本財価格の整合（Report 5節）を決める必要があります。順序を逆にすると、較正値が価格差を吸収します。

`Raw_Index.csv` は成立した65本の各実行フォルダ直下の原本（6,980件、約575MB）の大きさとSHA-256です。原本は作業環境に保持し、GitHubへの全量格納は未実施です。
