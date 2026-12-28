# 独立検算の引継ぎ（Business Work向け）

対象は `work/claude-handoff` の本フォルダ。固定Commitと照合結果は `Post_Fetch_Verification.md`。

## 再実行

1. `origin/work/chatgpt-handoff` の `handoff/chatgpt-m22-integrated-runtime-20261224` を `Setup.sh` で構築。
2. 構築先の `stages/bank_cb` を `Runtime/bank_cb` に置き換える。
3. `bash Code/run_batch.sh PKG ROOT M24AT_DELIVERY OUT Config/Jobs_Stage0.txt`（全OFF）で106 CSVの一致を確認。
4. Jobs_Stage1（個別・統合）、2（本線）、3（感度）、4（政策名対照）。
5. `Code/unit_tests.py`、`Code/checks.py`、`Code/build.py`、`Code/terminal_residual.py`。引数は各ファイル冒頭。

`run_batch.sh` はケースごとにGitへコミット・pushする。検算側では `Code/persist.sh` を無効化してから使う。

## 重点確認

1. `SPE_ROW_FA_HH=WITHIN`：総枠を超えないこと、他の買い手の減額、資金創出がないこと。
2. `SPE_CB_FACILITY=COND`：返済・利払・担保・相手勘定（BOJ/BANK）の対称、二重担保がないこと。
3. 配当：`dividend_declared − dividend_proxy` の分だけ受取側が動くこと。
4. `PASS50` と `IRR4` の結果（結論を左右する2感度）。
5. 消費減が供給能力制約と配分で説明できるか（本報告では未分解）。
6. 金利リスク指標の定義の妥当性。
7. 公開固定環境（Python 3.12.16ほか）での再現。
