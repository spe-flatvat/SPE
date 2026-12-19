# 再現手順（Reproduce）

入力（固定参照・コピーしない）:
- B12-12 統合全系列: commit `2812582f56f0e9e2cf564cf3c00732934c14c6db`, `handoff/rp024-b12-12-integrated-full-series-20261219/`
- Work一次統計抽出: commit `6d68061c02e6774647d1feda4aee35e91d0ce673`, `handoff/chatgpt-primary-statistics-acquisition-20261219/Data/Extracted/`
- Work連携基盤（契約参照）: commit `4e62cdbd254dd449bde0784b5736996e09361c9c`
- 依頼: `afa4ce63d66af9037e450e90f4e600c87e998cf0`

手順（納品フォルダ直下で。Python 3.13, pandas, numpy）:
```
python3 -I -B Code/run_income_formation.py <B12-12 dir> <Work Extracted dir> .
python3 -I -B Code/make_baseline.py <Work Extracted dir> .
```
- 1本目: 観測FY2024パラメータ抽出（セル追跡）→ 期首バランスシート生成 → 13シナリオ×30年 → 54項目チェック → Results/ 出力。約2秒。
- 2本目: Data/Baseline_Intake_2026.json（Work契約 spe-agent-baseline-v1）、出所・変換・識別不能台帳を生成し、Work検証関数の移植版で検証。
- 期待: `Results/Checks.csv` 54 PASS / 0 FAIL。実行ログは `Logs/Run.log`。
- 許容差（実行前に宣言、緩和なし）: 台帳恒等式 1e-8 兆円、基盤OFF回帰 1e-9、観測恒等式 0.15 兆円。
- `Data/Opening_Balance_Sheet_Foundation.csv` と `Data/Foundation_OFF_Annual_Sector_Summary_reference.csv` は前回納品（b52d4dbf / 343e23fd）からの写しで、回帰検査用。Work原本表（xlsx）は複製していない。
- Manifest.csv と SHA256SUMS.txt は自分自身を載せない（SHA256SUMS は Manifest を載せ、Manifest は SHA256SUMS.txt を載せない）。
