# 再現手順

固定入力（コピーしない）: 依頼 deba0e9d、所得形成 f8cd50ca、Work一次統計 6d68061c（`handoff/chatgpt-primary-statistics-acquisition-20261219/Data/Extracted/`）、Work接続基盤 4e62cdbd、B12-12 2812582f（`handoff/rp024-b12-12-integrated-full-series-20261219/`）。Python 3.13, pandas, numpy。

```
python3 -I -B Code/run_behavior.py <B12-12 dir> <Work Extracted dir> .
python3 -I -B Code/make_data_tables.py .
```
- 1本目: FY2024観測の抽出（セル追跡）→期首BS生成→22シナリオ（R0、B1–B7、感度8、人工6）と回帰用2実行→91検査→Results/。約4秒。
- 2本目: 行動パラメータ台帳、置換対象旧式、`Demand_Formation_Contract.json` を生成。
- 期待: `Results/Checks.csv` 91 PASS／0 FAIL。実行ログ `Logs/Run.log`。
- 許容差: 台帳・恒等式 1e-8 兆円、delegated回帰 1e-9、参照値再現 0.06、新経路回帰 5e-3（事後設定、Logs/Checker_initial_notes.log）。
- `Data/Opening_Balance_Sheet_Foundation.csv`、`Foundation_OFF_Annual_Sector_Summary_reference.csv` は前回納品（b52d4dbf／343e23fd）からの写し（旧期首条件B7用）。Work原表は複製していない。
- Manifest.csv と SHA256SUMS.txt は自分自身を載せない（SHA256SUMS は Manifest を載せ、Manifest は SHA256SUMS を載せない）。
