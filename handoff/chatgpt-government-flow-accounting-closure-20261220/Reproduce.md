# 再現

先行納品の再現手順で、固定M21の準備済み環境と先行改善ONの検証済みコードを用意する。先行資金循環統合ONの固定ディレクトリを `BASE`、先行改善ONの固定ディレクトリを `PRIOR`、今回納品を `D` とする。固定M21の作業ディレクトリにて実行する。

```bash
bash "$PRIOR/Code/Stage.sh" "$BASE" "$PRIOR" prior-stage
bash "$D/Code/Stage.sh" prior-stage "$D" gov-stage
export SPE_FCE_ROOT="$PWD/handoff/claude-fiscal-agent-funds-circulation-20261220"
export SPE_FISCAL_CASH=ON SPE_CLOSURE=ON SPE_GOV_UPSTREAM=ON
bash "$BASE/Code/Run.sh" gov-stage upstream
SPE_GOV_ACCOUNTING=ON bash "$BASE/Code/Run.sh" gov-stage full
SPE_GOV_ACCOUNTING=ON bash "$BASE/Code/Run.sh" gov-stage repeat
python3 -B "$BASE/Code/VerifyRun.py" full
python3 -B "$D/Code/Check.py" full upstream "$PRIOR/Results" review
python3 -B "$PRIOR/Code/Audit.py" full "$PRIOR/Results" review
```

前段の出力は比較と固定初期化にのみ使い、2027年以降の軌道を当年の解に投入しない。Manifestは自身とSHA256SUMSを除外し、SHA256SUMSはManifestを含み自身を除外する。保全照合は両ファイルを含む。
