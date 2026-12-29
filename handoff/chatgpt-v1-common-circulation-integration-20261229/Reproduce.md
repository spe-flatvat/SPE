# 再現

正式main固定 5b03c4e0ce8d91f8cb943c479c719f6fe1f8e1f1 の engine/m24_v1 を使用。Python 3.12.16、NumPy 2.3.5、pandas 2.2.3、SciPy 1.17.0。delivery、runtime、inputs は納品、新規実行先、空の入力ディレクトリの絶対パス。

    pkg="$PWD/engine/m24_v1"
    bash "$pkg/run.sh" setup "$runtime"
    patch --batch -d "$runtime/stages/bank_cb" -p1 < "$delivery/Code/Research_v2.patch"
    cp "$delivery/Code/Extend.py" "$runtime/stages/bank_cb/"
    python "$delivery/Code/Integrate.py" "$runtime/stages/bank_cb"
    cp "$pkg/Inputs/"* "$inputs/"
    cp "$delivery/Inputs/Export_Path_M24j_SQ.csv" "$inputs/"
    export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
    bash "$pkg/Run_Cases.sh" "$pkg/M22" "$runtime" "$delivery/Config/Jobs.txt" "$inputs" 6
    python "$delivery/Code/Results.py" "$fixed_raw" "$fixed_ledger" "$claude_annual" "$runtime/runs" "$analysis"

fixed_raw は正式生CSV b89f420 の重点3条件、fixed_ledger は f1520fc の保全 Verification_Ledger.csv、claude_annual は de3353c の研究 results/Annual.csv。analysis は新規出力先。FIXは償還状態修正だけ、ROWはORDERS、BANKはCAPACITYとVIABLE、JOINは統合、JOIN50は2075年までの統合。延長は人口2045–55年対数傾向、輸出2055年固定、非労働成長率−0.5%と背景リスク周期を継続。新しい複合事象は設定しない。詳細は Extend.py。

実運用では長期3件を優先枠で先に起動し、同じ実行先を共有した。元のキューは既存ディレクトリ検査により JOIN50 の重複起動を拒否した。30年は Batch.log、50年は Long.log を参照。単一キューで再現する場合、この優先枠操作は不要。
