# 再現

先行の国際決済改善ONを固定依存表どおり復元する。その検証済みの私的ステージを prior-external-stage、今回納品を D、資金循環統合ON納品を A、国際決済改善ON固定納品を P とする。固定M21作業ディレクトリで実行する。

```bash
bash "$D/Code/Stage.sh" prior-external-stage "$D" primary-stage
export SPE_FCE_ROOT="$PWD/handoff/claude-fiscal-agent-funds-circulation-20261220"
export SPE_FISCAL_CASH=ON SPE_CLOSURE=ON SPE_GOV_UPSTREAM=ON SPE_GOV_ACCOUNTING=ON SPE_GOV_INCOME=FULL SPE_FINANCE=FULL SPE_EXTERNAL=FULL
export SPE_PRIMARY_TABLE="$D/Data/BOP_Primary_FY.csv"
SPE_PRIMARY=CLASSIFY bash "$A/Code/Run.sh" primary-stage classify
SPE_PRIMARY=FULL bash "$A/Code/Run.sh" primary-stage full
SPE_PRIMARY=FULL bash "$A/Code/Run.sh" primary-stage repeat
mkdir review
python3 -B "$D/Code/Audit.py" full classify "$P/Results" "$D/Data" review
python3 -B "$A/Code/VerifyRun.py" full
```

BOPの原本PDFを Data に保持する。Extract.py の引数はPDFパス、固定SNAのData/Extracted、出力先。pdftotextとpandasが必要。Manifestは自身とSHA256SUMSを除外し、SHA256SUMSは自身を除外する。事後照合は両目録自身を含む。
