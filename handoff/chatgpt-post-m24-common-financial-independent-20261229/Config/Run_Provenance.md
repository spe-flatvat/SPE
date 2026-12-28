# 固定環境と実行経路

1. M22統合実行基盤の handoff/chatgpt-m22-integrated-runtime-20261224/Setup.sh を実行。固定依存は Setup.sh の Pins.txt と Overlay_SHA256SUMS.txt。検証ログは Logs/Setup.log。
2. Claude固定納品 990f3906b00ad9e8817e0d922f7f8b4aa6f7ae16 の Runtime/bank_cb を新規実行用 ROOT の stages/bank_cb に配置。
3. M24at固定版 9266075115c45552bc2f370f5f7e429e30007606 の handoff/claude-m24at-final-credit-closure-20261227/Repro_Code/repro.sh を起動。引数は順にM22パッケージ、ROOT、Config/Jobs.txt、M24at固定Config、並列数8。OMP_NUM_THREADS、OPENBLAS_NUM_THREADS、MKL_NUM_THREADSは各1。
4. 独立会計集計は Code/audit.py B0_RAW CLAUDE_RAW OUTPUT ROOT/runs、複合と政策名対照は Code/compare.py B0_RAW CLAUDE_RAW ROOT/runs OUTPUT、受理残差とOFF照合は Code/quality.py B0_RAW CLAUDE_RAW OUTPUT/Raw OUTPUT、制御試験は Code/dividend_test.py ROOT/stages/bank_cb OUTPUT/Dividend_Unit_Checks.csv。
5. 既存会計閾値の検査はClaude固定 Code/checks.py の入口にM24at固定検査コードと対象24原本、及び実行済み12原本を別々に渡した。OFFを同ランナー形式の OFF_GM_CP_P_SQ で検査するため検査用シンボリックリンクとジョブタグだけを追加した。計算ジョブと納品原本名は GM_CP_P_SQ。
