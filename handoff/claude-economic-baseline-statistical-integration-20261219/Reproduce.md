# 再現手順
1. 固定入力 B12-12 (`2812582f56f0e9e2cf564cf3c00732934c14c6db`, `handoff/rp024-b12-12-integrated-full-series-20261219/`) を `git fetch --no-tags https://github.com/spe-flatvat/SPE <SHA>` で取得。使用ファイルのSHA-256は前回基盤 `Data/Input_Identity.csv`。
2. `python3 -I Code/run_statistical_integration.py <B12-12ディレクトリ> <この配信ディレクトリ>` (Python3.13, numpy, pandas。約5秒)。Results/ と Data/Model_Initial_Conditions_2026.csv、Opening_Balance_Sheet_Statistical*.csv が再生成される。
3. Code/spe_agents は前回基盤(`b52d4dbf…`)のコピーに model.py の3パラメータ(wage_scale, cons_scale, ss_reserve_drawdown; 既定は前回と同一)を追加したもの。原本のSHA-256は Logs/Vendored_Foundation_Original_SHA256.txt。
4. 統計: Data/Source_Ledger.csv のURLから再取得。xlsx一次表は本ビルドで取得不能(Data/Acquisition_Attempts.csv)。再配布不可原本は同梱しない。
