# 再現

固定依頼 `ac53026933cd8cb6732fd4f1834f111e8a150371`、Work `1bd855f51788c634fe7dff34aca7c4594e5dbb24`、Claude `1cabba44a501e5b94354a8b5b65b1ab4f6ccb38a`。Work固定納品の再現手順を使って年次ネイティブステージを復元する。投資財価格は同じ固定Sources。新規計算の `SPE_GOV_CAPITAL` は空、先行C1/C2・C3の系列は固定比較CSVから読む。

```bash
delivery=/absolute/path/to/delivery
root=/absolute/path/to/native/work
fixed=/absolute/path/to/fixed/Work/Results
prior=/absolute/path/to/S3a/Results
prices=/absolute/path/to/fixed/investment/Sources
out=/absolute/path/to/new/results
mkdir -p "$out"
patch --fuzz=0 -d "$root/stages/bank_cb" -p1 < "$delivery/Code/AgentYear.patch"
cp "$delivery/Code/"{NativeUnderwriting,fin_underwriting}.py "$root/stages/bank_cb/"
python -B "$delivery/Code/Test_Native.py"
for spec in "SQ COMMON SQ" "F COMMON F" "N3 COMMON N3" "N3 BOTH N3_BOTH"; do
    read -r policy tax label <<< "$spec"
    bash "$delivery/Code/Run.sh" "$root" "$prices" "$policy" "$tax" "UW_${label}_ANCHOR" ON ON
    bash "$delivery/Code/Run.sh" "$root" "$prices" "$policy" "$tax" "UW_${label}_BS" '' ON
done
bash "$delivery/Code/Run.sh" "$root" "$prices" N3 BOTH UW_REPEAT ON ON
bash "$delivery/Code/Run.sh" "$root" "$prices" SQ COMMON UW_OFF '' ''
python -B "$delivery/Code/Collect.py" "$root/runs" "$fixed" "$prior" "$out"
python -B "$delivery/Code/Test_HTML.py" "$out/Comparison_Standalone.html"
```

固定Work作成時に収録した `SQ_OFF_FIXED`（S3a ON）と `SQ_BS_OFF`（S3a OFF）の生CSVを実行ルートに保持すると、追加監査CSVを除いて両SQ系列を出力単位で比較できる。S3a OFF比較についてはGitHubに固定された先行 `Byte_Identity.csv` だけでも検証する。Claude試験は元の納品に対し `Code/tests.py /path/to/Claude_Tests.csv`。固定290行の再現はClaude元納品の再現手順に沿い、必要な14原本は `Inputs/Fixed_Input_Check.csv` を参照する。判定後の仮定変更はネイティブ実計算に渡していない。

`Code/Verify_Custody.py BARE COMMIT PREFIX DELIVERY` に新規の空bareで取得した固定Commitを渡し、集合・サイズ・実バイトSHA-256を照合する。CSVの空欄は未同定または未実装、2026年の未実行箇所。既存政策・財政モデル側の掲載済み空欄も維持する。
