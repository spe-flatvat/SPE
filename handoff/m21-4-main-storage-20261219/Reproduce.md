# M21-4の収納・保全確認

M21-2固定版の納品ディレクトリを展開し、同版の Apply_Candidate.py を固定main 792e9d9012a844f50e1433d29ca0393c601a700f のクリーンな一時作業ツリーに対して実行する。適用コードは同一バイトで同梱した。コードは同ディレクトリにあるM21-2 Storage_Manifest.csvとCandidate/を入力に取る。M21-4 Storage_Manifest.csvはmain追加194件の照合用。185件の既存原本と engine/rp024/storage/ 以下の補助資料9件を収録したmain収納Commitは 2d168a8bc17e6879d3fa1614e0159568514729c6。

```sh
git init --bare custody
git -C custody fetch --depth=2 --no-tags https://github.com/spe-flatvat/SPE.git 2d168a8bc17e6879d3fa1614e0159568514729c6
python3 -B Verify_Main.py custody 2d168a8bc17e6879d3fa1614e0159568514729c6 Storage_Manifest.csv New_Custody.csv
sha256sum -c SHA256SUMS.txt
```

認証済みGit環境では、既存同名タグが無い場合に限り、Owner承認済みの指定SHAを通常pushする。両タグを同時に作成する場合はatomic pushを利用できる。既存同名が同じSHAなら再利用し、異なる場合は更新しない。

```sh
git ls-remote https://github.com/spe-flatvat/SPE.git 'refs/tags/m21-rp024-storage-source-*'
git push --atomic origin \
  4305016a334931046fbdf53a4e77c7fc1b417581:refs/tags/m21-rp024-storage-source-1 \
  548623a1661add542f991f569b8e2e7f4aa84a49:refs/tags/m21-rp024-storage-source-2
git ls-remote https://github.com/spe-flatvat/SPE.git 'refs/tags/m21-rp024-storage-source-*'
```

タグの候補包含は Dependency_Reachability.csv、今回のremote状態は Tag_Status.csv、pushの技術的制約は Tag_Push.log に記録した。
