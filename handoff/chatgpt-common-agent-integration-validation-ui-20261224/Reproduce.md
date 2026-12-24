# 再現

M22固定版 `9a96881749a195dc739e938c9da17b8ba026c015` にある Reproduce.md に従い、Python 3.12.16、NumPy 2.3.5、pandas 2.2.3、SciPy 1.17.0 の環境を用意する。M22 Setup.sh の終了を確認してから、別の新規実行先のステージへClaude CR固定版 `e6e0b359d5ef54a6c76a9b0ff06913194cca6c8e` の累積差分を一度適用する。M22とClaudeの納品チェックサムをそれぞれ照合する。

固定パッケージがローカルにない場合は、次の個別原本を用意する。

```bash
git init inputs-git
m22_pin=9a96881749a195dc739e938c9da17b8ba026c015
cr_pin=e6e0b359d5ef54a6c76a9b0ff06913194cca6c8e
git -C inputs-git fetch --depth=1 https://github.com/spe-flatvat/SPE.git "$m22_pin" "$cr_pin"
mkdir inputs
m22_path=handoff/chatgpt-m22-integrated-runtime-20261224
cr_path=handoff/claude-common-credit-risk-loan-pricing-native-20261224
git -C inputs-git archive "$m22_pin" "$m22_path" | tar -x -C inputs
git -C inputs-git archive "$cr_pin" "$cr_path" | tar -x -C inputs
m22="$PWD/inputs/$m22_path"
claude="$PWD/inputs/$cr_path"
(cd "$m22" && sha256sum -c SHA256SUMS.txt)
(cd "$claude" && sha256sum -c SHA256SUMS.txt)
```

```bash
(cd "$delivery" && sha256sum -c SHA256SUMS.txt)
bash "$m22/Setup.sh" "$root"
bash "$delivery/Code/Run.sh" "$m22" "$root" "$claude/Code/native_overlay"
python -B "$delivery/Code/Verify.py" "$root/runs" "$m22_reference_run/runs/CM_ON" "$claude/Results" independent-results
python -B "$delivery/Code/Extract.py" "$root/runs" comparison.json --commit e6e0b359d5ef54a6c76a9b0ff06913194cca6c8e --date 2026-12-24
python -B "$delivery/Code/Build_UI.py" comparison.json Comparison_Standalone.html
node "$delivery/Code/Test_UI.cjs" Comparison_Standalone.html
```

`m22_reference_run` は同じ固定環境によるM22起動の出力先。同一環境のM22生CSVが手元にない場合は、固定WorkのSHA-256表との比較を `python -B "$m22/Compare.py" "$root" "$root/runs/OFF" latest-work-identity.csv` で行う。個別サイズの確認は固定原本が取得できる範囲に限る。ケースごとの切替は Code/Run.sh を参照する。各ケースは逐次起動する。内部台帳用の生CSVはローカル照合に使う。公開設定と既存比較UIには触れず、単体HTMLはローカルファイルとして起動する。後続条件データの差替え方法は Code/Data_Format.md に記載。

暫定統合候補だけを再実行する場合は、累積差分を一度適用済みのステージで新規の実行名を使用し、各候補スイッチを明示的にクリアする。

```bash
env -u SPE_EXPECT_FORM -u SPE_BANK_ALLOC -u SPE_BANK_RISK -u SPE_BANK_RISK_PD \
    -u SPE_CR_RISK -u SPE_CR_PRICE -u SPE_CR_HURDLE \
    bash "$m22/Run.sh" "$root" "$delivery/Code/Integrated_Candidate.txt"
```
