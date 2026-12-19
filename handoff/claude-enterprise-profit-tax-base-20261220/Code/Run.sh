#!/bin/sh
# usage: sh Run.sh <work_results_dir(79bda945 Results)> <native_results_dir(95002c9a Results)> <sna_extracted_dir>
set -e; W=$1; N=$2; S=$3; H=$(dirname "$0")/..
python3 -I -B $H/Code/build_inputs.py $W $S $H/Data > $H/Logs/build_inputs.log
python3 -I -B $H/Code/run_analysis.py $H/Data $H/Results $W > $H/Logs/run_analysis.log
python3 -I -B $H/Code/finalize.py $H/Data $H/Results $W $N > $H/Logs/finalize.log
python3 -I -B $H/Code/test_bridge.py $H/Data $H/Results $W $S > $H/Logs/test_bridge.log
python3 -I -B $H/Code/make_vectors.py && python3 -I -B $H/Code/check_vectors.py $H/Data/Profit_Bridge_Test_Vectors.json > $H/Logs/check_vectors.log
