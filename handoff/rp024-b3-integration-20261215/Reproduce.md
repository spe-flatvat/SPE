# 系列B3 再実行・受領

## 実行

Python標準ライブラリ、Gitの対象コミットとそれらが固定する依存を要する。既存SPEのネイティブ実行入口を一時ディレクトリへ構成する。出力ディレクトリは各実行で新規パスを指定。全件完遂済みの出力を再集計する場合は実計算を省略できる。

python -B Run.py --repo /path/to/SPE --scratch /path/to/cache --out /path/to/base-probe  
python -B Run.py --repo /path/to/SPE --scratch /path/to/cache --out /path/to/facility --model FACILITY  
python -B Run.py --repo /path/to/SPE --scratch /path/to/cache --out /path/to/feedback --model FEEDBACK

BASE全系列の追加診断はB1固定版のNative_Check.pyに同梱N3_Reviews.csvを渡したネイティブ生出力を参照する。B1成果 Integrated_Annual.csv の主要公表値・家計を再利用する。BASEの再実行は代表平時・複合の同一性確認。

python -B Build.py --repo /path/to/SPE --base-raw /path/to/b1-native --base /path/to/base-probe --facility /path/to/facility --feedback /path/to/feedback --out /path/to/b3

UIは public/index.html と同階層の3つのJSデータファイルを置いて開く。BASEの年次キーが既定。FACILITYはF実計算とSQ/N3のBASE参照。UIのCSVリンクを使う場合は上位階層の年次原本も配置。

検証はPlaywrightとChromiumの環境で SPE_CHROMIUM=/path/to/chromium node Check_UI.cjs /path/to/b3。公開操作を要しない。

## 年次原本と判定

Annual_BASE.csv・Annual_FACILITY.csv・Annual_FEEDBACK.csvに、独立系列のみを収録。Series_Summary.csvにUI上の参照行を含む。試験条件の差分・累積値は毎年の非補間値。名目債務は条件付き。非収束の年次と計算終了時の施工量目標差はNonconvergence.csv。既存モデルと共通で比較できない有効労働は空欄、意味はN/A。財政はスコープ別CSVで、家計は年次原本の五分位と名目資源を参照。

最終パッケージ作成は python -B Manifest.py /path/to/b3。受領後は同スクリプトの --repo、--pin、--folder を指定してGit固定版の原本を照合する。
