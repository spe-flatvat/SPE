# M-25f 限定検算・比較UIの再現

## 固定入力

- [Business Work実行手順](https://github.com/spe-flatvat/SPE/blob/adaa0fc4865e884f7945e6c31445e5524b60c7f0/handoff/chatgpt-m25f-final-integrated-verification-20270102/Reproduce.md) と同じ正式v7.0およびM24ランナー。指定版は Python 3.12.16、NumPy 2.3.5、pandas 2.2.3、SciPy 1.17.0。OpenBLAS、OMP、MKL各1スレッド。
- [Claudeの補完手順・差分・台帳](https://github.com/spe-flatvat/SPE/tree/2d99a77534f311f0a64f007415d6da88bebdd168/handoff/claude-m25f-convergence-followup-20270102) と [固定DF原本](https://github.com/spe-flatvat/SPE/tree/b37a1c501dbd2e2af0c27acedc6cfda52ad08c50/handoff/claude-m25f-housing-cash-cost-20270102)。
- v7.0入力と既存照合証拠を維持。今回取得したBusiness Work生CSVの固定参照・実バイト確認は evidence/Fixed_Source_Proof.csv。

## 差分実行

1. 正式v7.0のRuntimeを複製し、M-25e固定版 ddc41a6dc861d81174cc5e618e814e7e4414f5c6 の apply_m25b、apply_m25a_e、apply_m25c、apply_m25d、apply_m25e を順に適用。
2. CAL 0e8087c24c95abad7710f27a2e2a03da3defcfc1 の M25E.py に置換し、HS 246be8c8083c49f32e536e84c64ad5be2b1a6e26 の apply_m25f.py を適用。次に固定DFの apply_m25g.py、apply_m25h.py を適用。
3. 上記Claude補完の apply_divbracket.py を適用。M24 M22/Setup.shの固定依存437点を照合して構築したランタイムにステージを配置。今回の反復用作業領域は空きのある一時領域を使用。
4. Business Workの Executed.txt の DF_M05_F と DF_M05_SQ の行だけを抽出し、両行末尾に SPE_M25F_DIVBRACKET=1 を追加した evidence/Jobs.txt を使用。固定 Run_Cases.sh に M22パッケージ、実行ルート、ジョブ、v7.0入力、並列数2を渡す。
5. `python Verify_Limited.py RUN/runs VERIFIED_WORK/raw OUTPUT` で独立集計。VERIFIED_WORK/raw は固定参照台帳の logical_path に沿って取得。新実行原本の照合は成果索引を参照。

## UIの閲覧

納品ディレクトリのルートで `python -m http.server 8000 --bind 127.0.0.1` を実行し、同じ端末のブラウザで `http://127.0.0.1:8000/ui/` を開く。ブラウザで計算エンジンを実行する必要はない。

再構築する際は、公開Version 1.01の public/compare/scenarios.js、Business Workの Annual_Comparison.csv、今回の追加系列・独立集計を使用する。

```sh
python Build_Comparison.py scenarios.js Annual_Comparison.csv evidence/Candidate_Extra_Series.csv evidence/New_Annual.csv evidence/Fixed_Population.csv ui
```

検算結果のCSVが存在しないときは、該当候補の通期を保留し、既存の完走値を表示する。390pxとPC幅のChromium試験は `python Test_UI.py /path/to/chromium`。
