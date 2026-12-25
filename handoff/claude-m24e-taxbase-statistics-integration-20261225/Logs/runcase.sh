#!/bin/bash
# usage: runcase.sh TAG  (env flags inherited)
cd /home/claude/m22w
P=/home/claude/m22w/pkg/chatgpt-m22-integrated-runtime-20261224
s=$(date +%s)
bash $P/Run.sh /home/claude/m22w/run-x /home/claude/m22w/cases/$1.txt > run-x/logs/driver_$1.log 2>&1
echo "$1 exit=$? sec=$(( $(date +%s)-s ))" >> /home/claude/m22w/times.txt
