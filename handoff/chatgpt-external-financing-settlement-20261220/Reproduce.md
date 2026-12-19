# 再現

先行金融・対外勘定改善ONの固定原本、固定M21ランナーと検証済み入力を用意する。最新先行納品を P、先行の作業ディレクトリを W、資金循環統合ON固定納品を A、本納品を D とする。先行の金融ステージを W の prior-finance-stage として準備する。

```bash
cd "$W"
bash "$D/Code/Stage.sh" prior-finance-stage "$D" external-stage
export SPE_FCE_ROOT="$PWD/handoff/claude-fiscal-agent-funds-circulation-20261220"
export SPE_FISCAL_CASH=ON SPE_CLOSURE=ON SPE_GOV_UPSTREAM=ON SPE_GOV_ACCOUNTING=ON SPE_GOV_INCOME=FULL SPE_FINANCE=FULL
SPE_EXTERNAL=OPENING bash "$A/Code/Run.sh" external-stage opening
SPE_EXTERNAL=FULL bash "$A/Code/Run.sh" external-stage full
SPE_EXTERNAL=FULL bash "$A/Code/Run.sh" external-stage repeat
mkdir review
python3 -B "$D/Code/Audit.py" full opening "$P/Results" "$D/Data" review
python3 -B "$D/Code/Chain.py" "$P/Results" opening full review
python3 -B "$A/Code/VerifyRun.py" full
```

統計抽出には pandas、xlrd、pdftotext を使う。Stats.py に納品Data、固定統計のData/Extracted、出力先を渡す。Manifestは自身とSHA256SUMSを除外し、SHA256SUMSは自身を除外する。事後照合は両目録を含める。
