# M21-3 再現手順（限定独立確認・代表実行経路）

Python 3、Git、curl互換の固定供給（環境でraw.githubusercontent.comが使える場合は不要）。作業領域は未作成の新規ディレクトリ。

```sh
D=<本納品フォルダ>; W=$(mktemp -d)/w; U=https://github.com/spe-flatvat/SPE
# 1) §1-2: M21-2固定版の取得照合・候補185件・一時適用（mainへは書込まない）
python3 -B $D/Code/Check_Storage.py $W/s1 $D/Results   # Results/Checks_Storage.csv を新規作成（既存なら失敗）
# 2) §3: 固定入力の自己回収（M21-1台帳385件→キャッシュ、固定作業ツリー2本）。M21-1台帳とRetrieve_Verify.pyはM21-1固定版から取得
git show dcfe525cb13314b87cbbb111fb47e4d76c8499df:handoff/claude-m21-1-storage-scope-20261219/Results/Storage_Inventory.csv > inv.csv
git show dcfe525cb13314b87cbbb111fb47e4d76c8499df:handoff/claude-m21-1-storage-scope-20261219/Code/Retrieve_Verify.py > RV.py
sh $D/Code/Prepare_Native.sh $W/s2 inv.csv RV.py
# 3) 代表実計算（F・C−0.5・複合、OFF→ON）。台帳外の固定ファイル52件は、通常環境ではFetch.pyがraw.githubusercontent.comから固定SHAで自動取得する。
#    遮断環境ではシムで供給（要求ログが $SHIM_LOG に残る）:
export PATH=$D/Code/shim:$PATH SHIM_LOG=$W/shim.log SHIM_REPO=<固定コミットを含むlocal clone>
sh $D/Code/Run_Native.sh $W/s2 $W/s1/main-test $W/native        # 約150秒×2（2CPU）。MODES=OFF SELECT_RISKS=BACKGROUND,COMPOUND で補足実行
# 4) 固定B12-12/14との比較
python3 -B $D/Code/Compare_Native.py $W/native <B12-12固定dir> <B12-14固定dir> out1.csv out2.csv
# 5) UI・注記、タグ包含
python3 -B $D/Code/Check_UI_Notes.py $W/s1/main-test $W/native $W/s1/m212/Interpretation_Notes.md <B12-16 Report.md> out3.csv
git init --bare tagchk && git -C tagchk fetch --no-tags --filter=blob:none $U '+refs/heads/*:refs/remotes/origin/*' '+refs/tags/*:refs/tags/*'
python3 -B $D/Code/Check_Tags.py tagchk inv.csv $W/shim.log <M21-1 Unresolved_References.csv> out4.csv
```
B12-12／B12-14固定ディレクトリは、M21-1台帳の `<commit>/<path>` キャッシュ（`$W/s2/cache/<sha>/handoff/…`）をそのまま使える。`Results/` 以下の表は上記の最終実行の出力。Manifest.csv・SHA256SUMS.txtは自分自身を載せず、SHA256SUMSはManifestを含み、ManifestはSHA256SUMSを載せない。
