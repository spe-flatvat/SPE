# B12-15 再現手順（独立検算）
前提: Python 3（本Workは3.13）、Git、Playwright＋Chromium headless shell。固定B12-12エンジン・キャッシュ・作業木は、B12-12固定版（2812582f…）のReproduce.mdで準備する。
1. B12-14固定原本（4305016a…）を空ディレクトリへ展開し、Manifest.csv・SHA256SUMS.txtで実バイト照合。
2. ON再現（無改変）: `python3 -B <B12-14>/Run_Financing.py --b1212 <B12-12原本> --engine <engine> --cache <cache> --trees <trees> --fixed <B12-11原本> --work run`（Code/Run_Rerun_ON.sh参照。約585秒）。
3. `python3 -I Code/Repro15.py <B12-14> run/native <out>` で固定原本と比較（許容: 数値絶対1e-9）。
4. `python3 -I Code/Check15.py <B12-14> <B12-12> <Claude B12-13> run/native <out>` で独立検算46項目。
5. `python3 -I Code/CheckUI15.py <B12-14> <B12-12> <out> <chromium>` でUI検証（390 CSS px、オフライン、UI無改変）。
閾値は事前宣言（数値1e-9、UI相対1e-12/絶対1e-9）。Manifest.csvはSHA256SUMS・自身を、SHA256SUMS.txtは自身を一覧しない。
