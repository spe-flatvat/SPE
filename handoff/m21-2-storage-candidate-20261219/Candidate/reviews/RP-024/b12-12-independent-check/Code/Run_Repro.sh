#!/bin/bash
# B12-12 独立検算の再現手順（環境依存の絶対パスは作業時の値。入力は固定Commitから取得した原本）
# 前提: 固定Commit 2812582f(B12-12納品68原本)・f2771411(B11-5補正統合)・816ca616(B11-5単体版)・2048da1f(Claude B12-11)・4dab1383(依頼)を取得済みの局所cloneを REPO とする。
# 作業ディレクトリ W に、T(B12-12原本)・B115(B11-5補正統合)・B11T(B12-11原本)・REPO を in/ へシンボリックリンクする。
set -u
W=/home/claude/b22; E=/home/claude/b11/Tfix; D=$W/T/handoff/rp024-b12-12-integrated-full-series-20261219
export PATH=/home/claude/b11/shim:$PATH   # raw.githubusercontent.com遮断のため git show を使う curl代替(納品Fetch.pyが呼ぶ)
cd $W
# 1) 固定ランナー(各1回、最大2並列)・固定アナライザー・固定UIビルダを無改変で実行
python3 -B $D/Run_Full.py --engine $E --cache /home/claude/b11/w/cache --trees /home/claude/b11/w/trees --fixed $W/in/B11T --work run
mkdir -p out
python3 -B $D/Analyze_Full.py --engine $E --cache /home/claude/b11/w/cache --work run --base $W/in/B115 --out out
cp $D/Report.md out/Report.md
python3 -B $D/Build_UI.py --fixed $W/standalone --out out
# 2) 自作の独立検算（納品コードは読み込まない）
python3 -I Code/Check12.py $W/in Results
# 3) 比較UI検証(390 CSS px・オフライン・Chromium headless shell)
python3 -I Code/Check_UI12.py $W/in Results /opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell
