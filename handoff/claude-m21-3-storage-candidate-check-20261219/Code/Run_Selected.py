#!/usr/bin/env python3
"""M21-3 最小実行用ラッパー（モデル・係数・政策・計算ロジックは変更しない）。
収納先のランナー（OFF: code/Run_Full.py、ON: code/Run_Financing.py）のソース中の RISKS 定数だけを COMPOUND 1件に置換して実行する。
usage: Run_Selected.py OFF|ON <収納済みrp024ディレクトリ> -- <各ランナーの引数>"""
import sys, os
from pathlib import Path
mode, base = sys.argv[1], Path(sys.argv[2]); rest = sys.argv[sys.argv.index("--") + 1:]
if mode == "OFF":
    f = base / "b12-12-policy-compliant-off/code/Run_Full.py"
    old, new = "RISKS=('BACKGROUND','TAIWAN','NANKAI','COMPOUND')", "RISKS=('COMPOUND',)"
else:
    f = base / "b12-14-crisis-financing-on/code/Run_Financing.py"
    old, new = "\"RISKS=('TAIWAN','NANKAI','COMPOUND')\"", "\"RISKS=('COMPOUND',)\""
sel = os.environ.get("SELECT_RISKS", "COMPOUND").split(",")      # 既定は COMPOUND のみ。OFFの背景比較列を埋める確認では BACKGROUND,COMPOUND
tup = "(" + ",".join(repr(x) for x in sel) + ("," if len(sel) == 1 else "") + ")"
new = new.replace("('COMPOUND',)", tup)
src = f.read_text(); assert src.count(old) == 1, "RISKS marker"
sys.argv = [str(f), *rest]
exec(compile(src.replace(old, new), str(f), "exec"), {"__name__": "__main__", "__file__": str(f)})
