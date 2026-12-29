# 研究版の再現

固定コードは正式V1 `5b03c4e0ce8d91f8cb943c479c719f6fe1f8e1f1` の engine/m24_v1、先行Work `3ced21b989e3b4c4ef9696d0be7726ad540730d2` の handoff/chatgpt-v1-common-circulation-integration-20261229、Claude研究 `f5384cb069b51712d6b2437bf8cdc3a8a488da8a`。生原本の固定参照は `d0b8543f9dbf0cc3cb7178a9f8f59aeb3f3a5ffb`。

Python 3.12.16 と正式パッケージ requirements.txt を使用。pkg、work、delivery、runtime、inputs、claude は各ディレクトリの絶対パス。入力先と実行先を新規作成する。

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
bash "$pkg/run.sh" setup "$runtime"
stage="$runtime/stages/bank_cb"
patch --batch -d "$stage" -p1 < "$work/Code/Research_v2.patch"
cp "$work/Code/Extend.py" "$stage/"
python -B "$work/Code/Integrate.py" "$stage"
python -B "$delivery/Code/Recovery_Patch.py" "$stage"
python -B "$delivery/Code/Solver_Depth.py" "$stage"
python -B "$delivery/Code/Connect.py" "$stage"
python -B "$delivery/Code/Connect_Household.py" "$stage"
mkdir -p "$inputs"
cp "$pkg/Inputs/"* "$inputs/"
cp "$work/Inputs/Export_Path_M24j_SQ.csv" "$inputs/"
bash "$pkg/Run_Cases.sh" "$pkg/M22" "$runtime" "$delivery/Config/Priority.txt" "$inputs" 5
bash "$pkg/Run_Cases.sh" "$pkg/M22" "$runtime" "$delivery/Config/Controls.txt" "$inputs" 6
bash "$pkg/Run_Cases.sh" "$pkg/M22" "$runtime" "$delivery/Config/Guard.txt" "$inputs" 3
python -B "$delivery/Code/Verify_Input.py" "$claude" "$work"
python -B "$delivery/Code/Compare_Recovery.py" "$runtime/runs" "$work" "$claude" "$delivery"
```

Claudeの入力ディレクトリは研究固定のファイルと原本保全固定の raw/、Raw_Custody_Ledger.csv を収載する。集計はステージ crx2 の ALL75 を本体とする。新旧の日付は2026年を基準年とし、年次求解は2027年から。長期延長条件は先行Workの Extend.py に従う。

## 比較設定

- SAFE75、SAFE55はH3家計国債注文にも信用リスク係数を適用し、償却の自己資本減額を保全余力全額以内に制限。JOIN75、JOIN55は、旧償却上限を対照として使用し、期首有限外貨枠600兆円、政府注文の信用リスク感応、既存の資本バッファー付き償却・借換え・配当平滑化を接続。
- GOV75、FX75、REC75は政府注文、有限外貨、信用回復経路をそれぞれ単独オン。BASE75は新規機構を切る。先行Workの機構は各ケース共通。
- CLAUDE75は無制約外貨の研究対照。
- FX300、FX1200はN3の有限外貨枠感度。GOVRATEはSQの需要に使う利回り提示値だけを変更し、実際の利払金利には触れない。REC0は償却と企業配当平滑化を併せて切るため、資本単独の感度ではない。A15はSQのAnderson記憶15。
- 有限枠は期首ストックとし、外貨決済額のみを減額。固定為替・期中の外貨補充ゼロを仮定する。600・300・1200はモデル開始時に仮定する感度条件で、実測外貨資金や外貨供給保証を表さない。
