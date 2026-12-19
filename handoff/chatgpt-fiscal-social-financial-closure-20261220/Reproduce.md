# 再現

先行納品 `6cf8837e8f123b2997c26b6bae98f0564f986b6d` の再現手順で、固定M21作業ツリー・検証済みキャッシュ・取得済み原本を用意する。ここでは先行納品の絶対パスを `P`、本納品を `D` とする。先行の作業ディレクトリを起点として次を実行する。準備済みキャッシュは再利用できる。

```bash
bash "$D/Code/Stage.sh" "$P" "$D" closure-stage
export SPE_FCE_ROOT="$PWD/handoff/claude-fiscal-agent-funds-circulation-20261220"
export SPE_FISCAL_CASH=ON SPE_CLOSURE=ON
bash "$P/Code/Run.sh" closure-stage closure-main
SPE_CLOSURE_CASH_TEST=HH bash "$P/Code/Run.sh" closure-stage closure-hh
SPE_CLOSURE_CASH_TEST=NFC bash "$P/Code/Run.sh" closure-stage closure-nfc
python3 -B "$P/Code/VerifyRun.py" closure-main
python3 -B "$D/Code/Audit.py" closure-main "$P/Results" closure-evidence
python3 -B "$D/Code/Compare.py" closure-main closure-hh closure-nfc "$P/Results" closure-evidence
```

比較・保全のための目録はManifest自身とSHA256SUMSを除外し、SHA256SUMSはManifestを含み自身を除外する。事後取得の固定比較は全納品原本を対象とする。
