# SPE M-25f｜限定独立検算・初級比較UI作成
Status: OWNER REQUEST / LIMITED INDEPENDENT VERIFICATION AND COMPARISON UI
対象: Plus Work
## 固定基準
- Claude解法補完: 2d99a77534f311f0a64f007415d6da88bebdd168 / handoff/claude-m25f-convergence-followup-20270102/
- Business Work独立検算: adaa0fc4865e884f7945e6c31445e5524b60c7f0 / handoff/chatgpt-m25f-final-integrated-verification-20270102/
- DF原本: b37a1c501dbd2e2af0c27acedc6cfda52ad08c50
- 公開Version 1.01: e66f9a5bb400c75d247cb8bf504e0a1dd11e92c4
- 正式v7.0: d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74
## 独立検算
固定報告・差分・再現手順・原本索引を自己回収し、必要原本の実バイト同一性を確認。Business Workの既存11ケースPASSを維持する。正式環境を既存証拠に従って構築し、SPE_M25F_DIVBRACKET=1で複合リスク・非労働成長−0.5%のFとSQを実行。Fの2038年度収束・2055年度完走、反復残差、現金・相手勘定、納入基準GDP、年次値を独立検算する。許容差・反復上限・経済規則の不変をコードで確認。残り10ケースのPASS再利用可否を影響範囲と証拠に基づき判断し、必要な追加実行のみ行う。Claude自己検査を独立PASSとしない。既存GDP支出側FAIL2件の原記録と納入基準検算を保持。i028/i047/i048はCloseしない。正式環境構築不能・停止の場合は限定STOPとし、代替環境を明記。
## 初級相当比較UI
Version 1.01のCOMPAREを固定版から再利用し、Owner採否判断用の実際に動くHTML/JS/CSSを作成する。SQ/F/N3、平穏/複合、非労働成長0%/−0.5%、2027–2055年度。初期グラフは実質GDPと実質家計可処分所得、独立指標選択は既存COMPAREの定義・取得可能な系列を継承。2055年度値と29年度累計対SQ差を表示（ストックは累計しない）。v7.0/v7.5候補切替と同一条件の版間差を表示。正式v7.0の平穏追加値の環境留保を維持。候補は未採用と明示し、各ケースの固定出典・検算状態・環境を表示。未完走・未検証値を正式値として表示しない。必要なら候補の該当表示を保留し、他の作業を継続。既存固定原本を使い、UIのためだけの再計算はしない。ブラウザ内実計算は不要。Android幅390px程度とPC幅で表示、操作、桁折返し、リンク、コンソール、数値照合を試験。実機未試験なら明記。単独ローカルHTTPで閲覧可能な構成とし、RP-025に再利用可能な形で納品。正式公開資材は変更しない。
## 成果
work/chatgpt-handoff の handoff/chatgpt-m25f-limited-verification-compare-20270102/ に Report.md、Verification.md、Comparison.md、実行可能な比較UI（HTMLと必要な依存資材）、閲覧手順、環境・再現手順、新規生CSVまたは既存固定原本参照索引、サイズ・SHA-256索引を格納。新規原本を固定Commitから再取得しサイズ・実バイトSHA-256を照合。ZIP禁止。大容量原本の重複格納を避ける。UI作成・試験と独立検算の達成状態を区別する。
## 境界
main、正式Engine、公開版、政策裁定を変更しない。M-25g正式AcceptanceはOwner裁定まで保留。Pyodide全件試験は別工程。追加開始承認を待たず許可範囲の実行・成果引渡しまで進める。
