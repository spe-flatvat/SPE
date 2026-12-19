#!/bin/bash
# B12-10 静的診断の再現手順（新規ネイティブ実計算なし）。固定原本は変更しない。
set -u
T9=${T9:?B12-9固定成果(72500ce7)}; C9=${C9:?Claude B12-9検算固定成果(20d3c008)}; W=${W:?作業ディレクトリ}
mkdir -p $W/in && ln -sfn $T9 $W/in/T9 && ln -sfn $C9 $W/in/C9
python3 -I $(dirname $0)/Check10.py $W/in $W/res > $W/check.log 2>&1
