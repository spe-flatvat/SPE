# M-25f 限定独立検算

## 固定根拠と範囲

Python 3.12.16、NumPy 2.3.5、pandas 2.2.3、SciPy 1.17.0、数値ライブラリ各1スレッド。M22固定依存437点を実バイト照合。正式v7.0のRuntimeと入力、M-25e・CAL・HS・DF・補完コードの固定台帳を照合した。初回の実行は作業ボリューム残量が約324MBの時点で旧ランナーの一時worktree生成がexit 120となった。空きのある一時領域に移し、同一設定で再実行した。

固定DF補完で変わる AgentYear.py の差分は Claude の stage_divbracket.diff と一致。追加は配当上限1変数の試行値を選ぶ補助と反復ログの印のみ。元の収束判定、TOL 1×10⁻⁸、反復上限1800、経済規則と案件設定を維持。SPE_M25F_DIVBRACKETは既定OFFで、今回の指定2件のみON。

## 今回の独立再実行

| 複合・−0.5% | 2038年度反復 | 2047年度反復 | 全29年度の最大受理残差 | 2055実質GDP | 2055実質所得 |
|---|---:|---:|---:|---:|---:|
| F | 127 | 138 | 9.7971e-09 | 385.025515 | 216.904779 |
| SQ | 60 | 136 | 9.9410e-09 | 384.743815 | 212.429920 |

金額は兆円。両ケースは2055年度まで完走し、2038年度Fの最終残差は 8.7143e-09。原本から29年度ずつ再集計し、34項目すべてPASS。納入基準GDPの最大残差は 1.0004e-11兆円、家計現金・クーポンの橋渡しは 8.9516e-09兆円。詳細は [Checks.csv](evidence/Checks.csv) と [New_Annual.csv](evidence/New_Annual.csv)。

Claude別環境2ケースとの最大絶対差（兆円）は実質GDP 1.1369e-13、実質家計可処分所得 1.1369e-13、政府債務 1.3642e-12。比較であり実バイト同一の主張ではない。

## 既存PASSの再利用

Business Workの既存11ケースPASSは原記録として保持。修正ONの12ケース構成では、2件を限定再実行し、残り10件は固定の正式環境ログの通常反復が62〜68回で、修正が初めて発動し得る100回に達していないことを確認して既存値を継承した。Claudeが別環境で10件のCSV同一を確認した自己検査は補助証拠。今回の独立根拠は正式環境の固定ログと発動条件のコード。固定生CSV72点の取得・照合は [Fixed_Source_Proof.csv](evidence/Fixed_Source_Proof.csv)、10ケースの根拠は [Reuse_Proof.csv](evidence/Reuse_Proof.csv)。

既存完走11ケースの319年次から GDP（実質・名目）、実質可処分所得、政府債務、実質企業資本形成、実質家計消費を固定生CSVから再集計し、Business Workの比較CSVとの最大絶対差は 4.55×10⁻¹³兆円。これは既存値の転記照合。

## 既存FAILと裁定境界

[Business Workの停止原記録](https://github.com/spe-flatvat/SPE/blob/adaa0fc4865e884f7945e6c31445e5524b60c7f0/handoff/chatgpt-m25f-final-integrated-verification-20270102/DF_M05_F_Stop.log) と、[支出側GDPの既存FAIL 2件および納入基準の検算](https://github.com/spe-flatvat/SPE/blob/adaa0fc4865e884f7945e6c31445e5524b60c7f0/handoff/chatgpt-m25f-final-integrated-verification-20270102/GDP_Trace.csv) を固定参照で維持。既存FAILはDW系N3の複合2042年度と平穏2041年度の発注・納入差。納入基準の残差は −5.96×10⁻¹⁰、−1.06×10⁻¹⁰兆円。今回のDFの収束対応とは別件。i028/i047/i048はClose対象外。M-25gのAcceptanceはOwner裁定を待つ。
