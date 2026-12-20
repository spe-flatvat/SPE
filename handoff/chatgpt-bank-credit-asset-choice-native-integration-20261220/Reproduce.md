# 再現

対象はM21共通ジョブのSQ C−0.5%平時2026–2055年。2026年は名目600、実質580の固定アンカー。以下の `root` は作業ルートで、`source` は固定依頼書Commit `be90f225bcd0589706fd2618c9e7b220e65667cd` のチェックアウト、`delivery` は本納品原本のディレクトリ。ビルド・実行ディレクトリを新規に作成する。

前工程 `422533b11d9a01addc5a87956b568ec85a542b01` の再現手順に沿って固定M21台帳と資金循環統合の `Prepare.sh` を用い、`workspace` と `fiscal-source.git` を用意する。前工程と同じ企業利益・社会保障・中央銀行・財政・一次統計を使う。BOJ入力とClaude銀行納品を固定Commitから取得する。

```bash
cd "$root"
mkdir -p inputs bank-runs
git -C source archive 2f1c15610c21a69de47f81317cfdebb15c9f026e \
  handoff/claude-financial-agent-credit-supply-20261220 | tar -x -C inputs
git -C source archive 1ef41775b14bd10874e63b5a5083c6800131620c \
  handoff/claude-bank-credit-asset-choice-validity-20261220 | tar -x -C inputs
ln -s source/handoff/chatgpt-central-bank-income-remittance-native-integration-20261220 cb
bash "$delivery/Code/Stage.sh" "$root/source/handoff" "$root/stages"
python3 "$delivery/Code/Verify_Inputs.py" "$root" "$delivery"
PYTHONPATH=stages/bank python3 -B "$delivery/Code/Test_Integration.py"
for case in C1E0 C1E1 C2E1 C1E0L2A C1E1L1 C1E1L2A C1E1L2B C1E1L3 C2E1L1 C2E1L2A C2E1L2B C2E1L3; do
  bash "$delivery/Code/Cases.sh" "$root" "$case" "$root/bank-runs/$case"
done
bash "$delivery/Code/Cases.sh" "$root" C1E1L3 "$root/bank-runs/C1E1L3repeat"
bash "$delivery/Code/Off.sh" "$root" "$root/bank-runs/OFF"
python3 -B "$delivery/Code/Analyze.py" "$root" "$delivery"
```

各年次の資産別実行は、企業・家計の引出、銀行の対外債権取得、金融機関の国債取得の実行表から突合した。申請欄は共通ジョブの追加信用等への申込みで、企業の当初希望は更新・拡張希望を参照する。資産別期待損失は収益判定に使う診断量。実損失と区別する。空欄はアンカー年に試算しない値や対応しない制度項目。金額は兆円。実質系列は年次ネイティブデフレータで換算した。ストックは年末値、累計は期間内フローの和。

C1・C2の既存選択と他のE1設定は `Cases.sh` に固定。L1は企業の追加申込みを既存債務上限と符号付き営業現金、既存5年満期の診断上限に通す。L2AはROWのみ追加の収益ハードルを適用。L2Bは全資産の既存期待純収益・流動性原単位で順位づけ。L3は両者を適用。既存信用の貸出枠、貸出取引・債権原簿、決済順序は継続使用する。

保全検証は新規bareリポジトリへ納品CommitをGitHubから取得し、`Code/Verify_Custody.py` を用いる。比較レシートは固定納品の外に置く。
