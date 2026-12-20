# 再現手順

Python 3.12、NumPy、pandas、SciPy、openpyxlを使用する。固定Work `0e2b02048ec39275cad8575a98f4e75ab438825c` の再現手順に従い、新規作業ルートに銀行・中銀M1、S1〜S4、取引信用の順でステージを作る。前回Workの条件付試行パッチは今回のパッチに含まれる。ベースは条件付試行パッチ適用前。M21依存の固定パス・サイズ・SHA-256は前回納品の台帳、今回の照合結果は `Results/Fixed_M21_Verification.csv` を参照する。

```bash
stage="$root/stages/bank_cb"
for f in AgentYear NativeTrade WedgeSolve; do
    patch --fuzz=0 -d "$stage" -p1 < "$delivery/Code/$f.patch"
done
cp "$delivery/Code/fulfilment.py" "$stage/"
PYTHONPATH="$stage" python3 -B "$delivery/Code/Test_Native_Accrual.py"
d="$root/handoff/chatgpt-bank-central-bank-liquidity-native-integration-20261220"
export OPENBLAS_NUM_THREADS=1
export SPE_BANK_CB=M1 SPE_S1_CASH_DELIVERY=DIAGNOSTIC SPE_TRADE_DAYS=2
bash "$d/Code/Cases.sh" "$root" C1E1D2 "$root/runs/SQ_integrated"
bash "$d/Code/Cases.sh" "$root" C1E1D2 "$root/runs/SQ_repeat"
python3 -B "$delivery/Code/Check_Series.py" "$root/runs/SQ_integrated" "$results" SQ
```

固定Claude `9c587c8e9b64ace6c312cbe813858dfff112bb8e` の `handoff/claude-performance-accrual-closure-20261220/` を別の作業ディレクトリに展開する。そのディレクトリで `sha256sum -c SHA256SUMS.txt` と `python3 -B Code/tests.py` を実行する。今回の `fulfilment.py` はその原本と同一。取引信用純関数は既存Workと今回の固定Claudeのバイト同一を確認済み。

固定C2の再試行は今回のパッチ適用前のステージで行う。固定WorkのC2と同じC2E1D2・M1・信用2日・現金履行診断を選択し、`SPE_TRADE_SOLVE=BRACKET SPE_TRADE_SOLVE_YEARS=2049,2052` と固定Workの `Code/Bracket_Upper.txt` の値を `SPE_TRADE_UPPER` に指定する。隔離再試行では、先に今回の統合パッチを適用していない独立ステージを用意する。そのステージの `AgentYear.py` に `Code/C2_Fixed_Replay.patch`、`WedgeSolve.py` に `Code/WedgeSolve.patch` を適用し、上記に `SPE_C2_RESTART_YEAR=2052 OPENBLAS_NUM_THREADS=1` を加える。2049年の既存処理はそのまま残し、2052年のみ前年の国内向け注文と楔を起点に端点・初期値を追加する。 M21 OFF回帰はWork `8d64c5347aeddfacff22c8b8e914b1f322be17fe` の `Code/Off.sh` にルート、出力パス、`bank_cb` を渡して実行する。

固定納品の保全は空のbareリポジトリへ納品コミットを事後取得し、`Code/Verify_Custody.py BARE COMMIT LOCAL PREFIX RECEIPT` を実行する。保全票は固定納品ディレクトリの外に置く。

S1の検証には同じSQ環境で `SPE_S1_INTERVENTION=EXPORTS` と `SPE_S1_INTERVENTION=INVESTMENT` を別々の起動へ渡す。介入は2027年、追跡は2028年まで。出力の集計は `Code/Collect.py`、税源・供給境界の棚卸しは `Code/Check_Coverage.py`。固定Workとの比較には `Results/Annual_Cases.csv` から `LATE` の30年だけを選び、集計の任意第4引数に渡す。コードの実行には `python3 -B` を使用する。
