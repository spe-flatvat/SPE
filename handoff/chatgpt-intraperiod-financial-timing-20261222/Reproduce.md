# 再現

固定依頼 `b0762366c653fb5bf1f6d6ed0addd1bea85cd73f`、Work `a8ba96318defa16f35d683e8fcc803669ab6dea0`、Claude `e7fd424c417abccc4f3c8caf8a872e54d50d2e68`、前段Work `be1b539786b075e2eafbebdeadab81e23266fa09`。

Workの固定Reproduce.mdの手順で、企業債務診断・R0・資本ON-1・複数枝診断を適用済みのネイティブ実行ルートを用意する。必要な段階コードは `Inputs/Stage_Source_Identity.csv`、固定投資財価格はWorkと同じSources。再現前にClaude固定納品のルートで `sha256sum -c SHA256SUMS.txt` と `python -B Code/tests.py` を実行する。

```bash
delivery=/absolute/path/to/delivery
root=/absolute/path/to/native/work
prices=/absolute/path/to/fixed/investment/Sources
income=/absolute/path/to/fixed/bank-income-credit-feedback
fixed=/absolute/path/to/fixed/equilibrium-branch/Results
out=/absolute/path/to/output
logs=/absolute/path/to/logs
mkdir -p "$out" "$logs"
patch --fuzz=0 -p1 -d "$root/stages/bank_cb" < "$delivery/Code/AgentYear.patch"
cp "$delivery/Code/"{Intraperiod,timing}.py "$root/stages/bank_cb/"
python -B "$delivery/Code/Test_Intraperiod.py"
bash "$delivery/Code/Run.sh" "$root" "$prices" "$income" "$logs" "$delivery/Code/Cases.csv"
python -B "$delivery/Code/Fixed_Evidence.py" "$fixed" "$out"
python -B "$delivery/Code/Collect.py" "$root/runs" "$fixed" "$out"
python -B "$delivery/Code/Order_Stages.py" "$root/runs" "$out"
python -B "$delivery/Code/Test_HTML.py" "$out/Comparison_Standalone.html"
```

実行先の各ケースは空にする。既存100系列を再計算せず、4政策の初期値1.0とN3置換100%の0.8/0.9、代表再実行、機能OFF回帰を実行する。OFFは経済規則と求解時の入力を代表ONと同一にし、入力切り分けの出力だけ無効化する。

GitHub保全は新規bareへ固定Commitを取得し、`Code/Verify_Custody.py BARE COMMIT PREFIX DELIVERY` で集合、サイズ、実バイトSHA-256を照合する。
