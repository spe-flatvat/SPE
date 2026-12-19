# 再現

固定依存表に従い前段のM21作業ディレクトリを用意する。先行上流構造改善ONの私的ステージを `prior-government-stage`、同固定納品絶対パスを `G`、資金循環統合ONの固定納品絶対パスを `A`、本納品を `D` とする。先行の作業ディレクトリから以下を実行する。

```bash
bash "$D/Code/Stage.sh" prior-government-stage "$D" income-stage
export SPE_FCE_ROOT="$PWD/handoff/claude-fiscal-agent-funds-circulation-20261220"
export SPE_FISCAL_CASH=ON SPE_CLOSURE=ON SPE_GOV_UPSTREAM=ON SPE_GOV_ACCOUNTING=ON
SPE_GOV_INCOME=PAYROLL bash "$A/Code/Run.sh" income-stage payroll
SPE_GOV_INCOME=FULL bash "$A/Code/Run.sh" income-stage full
SPE_GOV_INCOME=FULL bash "$A/Code/Run.sh" income-stage repeat
mkdir evidence
python3 -B "$D/Code/Verify.py" full payroll "$G/Results" evidence
python3 -B "$D/Code/Residuals.py" full evidence
python3 -B "$A/Code/VerifyRun.py" full
```

追加フラグなしで固定先行の取引・所得・消費式を選ぶ。目録のManifest行は自身とSHA256SUMSを、SHA256SUMSは自身を除外する。事後取得は目録自身も含めた全納品原本を比較する。
