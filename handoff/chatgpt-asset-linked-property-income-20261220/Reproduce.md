# 再現

固定依存表に従い、M21の作業ディレクトリと先行第一次所得ONの検証済みステージ prior-primary-stage を準備する。先行第一次所得ONの固定納品を P、資金循環統合ON固定納品を A、今回納品を D とする。同じ固定M21作業ディレクトリから実行する。

```bash
bash "$D/Code/Stage.sh" prior-primary-stage "$D" asset-stage
export SPE_FCE_ROOT="$PWD/handoff/claude-fiscal-agent-funds-circulation-20261220"
export SPE_FISCAL_CASH=ON SPE_CLOSURE=ON SPE_GOV_UPSTREAM=ON SPE_GOV_ACCOUNTING=ON SPE_GOV_INCOME=FULL SPE_FINANCE=FULL SPE_EXTERNAL=FULL SPE_PRIMARY=FULL
export SPE_PRIMARY_TABLE="$P/Data/BOP_Primary_FY.csv"
export SPE_ASSET_TABLE="$D/Data/External_Yields.csv"
SPE_ASSET=OPENING bash "$A/Code/Run.sh" asset-stage opening
SPE_ASSET=FULL bash "$A/Code/Run.sh" asset-stage full
SPE_ASSET=FULL bash "$A/Code/Run.sh" asset-stage repeat
mkdir review
python3 -B "$D/Code/Audit.py" full opening "$P/Results" review
python3 -B "$A/Code/VerifyRun.py" full
```

Extract.py の引数は固定納品内の財務省IIP PDF、固定納品のBOP_Primary_FY.csv、固定資金循環を含むData/Extractedと出力先。pdftotextとpandasが必要。国内国債保有は2026年1～3月期末のBOJ観測をモデル期首へ近似した。全国IIPは2025年末確定値。前年比較とモデルアンカーに動学調整をかけず、期首非現金残高として扱う。Manifestは自身とSHA256SUMSを除外し、SHA256SUMSは自身を除外する。固定納品の事後照合は両目録を含む。
