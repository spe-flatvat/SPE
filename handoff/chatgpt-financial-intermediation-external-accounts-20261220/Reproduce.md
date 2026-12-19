# 再現

先行政府所得形成納品の手順に従い、固定M21ランナーと先行の検証済みステージを準備する。資金循環統合ONディレクトリを A、先行政府所得形成納品を P、本納品を D とする。既存M21作業ディレクトリから実行する。

```bash
bash "$D/Code/Stage.sh" prior-income-stage "$D" finance-stage
export SPE_FCE_ROOT="$PWD/handoff/claude-fiscal-agent-funds-circulation-20261220"
export SPE_FISCAL_CASH=ON SPE_CLOSURE=ON SPE_GOV_UPSTREAM=ON SPE_GOV_ACCOUNTING=ON SPE_GOV_INCOME=FULL
SPE_FINANCE=INTEREST bash "$A/Code/Run.sh" finance-stage domestic
SPE_FINANCE=FULL bash "$A/Code/Run.sh" finance-stage full
SPE_FINANCE=FULL bash "$A/Code/Run.sh" finance-stage repeat
mkdir review
python3 -B "$D/Code/Audit.py" full domestic "$P/Results" review
python3 -B "$A/Code/VerifyRun.py" full
```

前段の給与のみの試行は先行作業領域の出力を再利用し、固定納品の比較表の共通系列を照合する。給与試行の全部門資金指標は前段の固定納品外。固定で受領した二つの通常実行と区別する。Manifestは自身とSHA256SUMSを除外し、SHA256SUMSは自身を除外する。事後取得では目録自身を含め全原本を照合する。
