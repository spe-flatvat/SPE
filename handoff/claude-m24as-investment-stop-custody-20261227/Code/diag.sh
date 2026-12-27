#!/bin/bash
# usage: diag.sh NAME BASE_TAG END ENV=VAL...   (diagnostic run in its own root; not a result of the main line)
W=/dev/shm/as; D=$W/del/handoff/claude-m24ar-final-comparison-20261227; name=$1; base=$2; end=$3; shift 3
line=$(grep "^$base " $D/Config/Jobs.txt); line="$name ${line#* } END=$end $*"
printf '%s\n' "$line" > $W/diagjobs/$name.txt
rm -rf $W/diag/runs/X_$name
bash $D/Repro_Code/repro.sh $W/pkg/handoff/chatgpt-m22-integrated-runtime-20261224 $W/diag $W/diagjobs/$name.txt $D/Config 1
grep -h 'DIAG_SEED' $W/diag/logs/X_$name.log $W/diag/logs/driver_$name.log 2>/dev/null | head -5
python3 -I -B $W/sum.py $name
