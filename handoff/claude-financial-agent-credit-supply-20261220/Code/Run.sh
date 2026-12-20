#!/bin/sh
# usage: sh Run.sh <prior_ON Results 79bda945> <native Results 95002c9a> <profit Results 881cee67> <sna Extracted 6d68061c>
set -e; P=$1; N=$2; F=$3; S=$4; H=$(dirname "$0")/..
python3 -I -B $H/Code/build_fin_inputs.py $P $N $F $S $H/Data > $H/Logs/build_fin_inputs.log
python3 -I -B $H/Code/run_fin.py $H/Data $H/Results > $H/Logs/run_fin.log
python3 -I -B $H/Code/finalize_fin.py $H/Data $H/Results > $H/Logs/finalize_fin.log
python3 -I -B $H/Code/test_fin.py $H/Data $H/Results $P > $H/Logs/test_fin.log
python3 -I -B $H/Code/make_fin_vectors.py && python3 -I -B $H/Code/check_fin_vectors.py $H/Data/FIN_Credit_Test_Vectors.json > $H/Logs/check_fin_vectors.log
