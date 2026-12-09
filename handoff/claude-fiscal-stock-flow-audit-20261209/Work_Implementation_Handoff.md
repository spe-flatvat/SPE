# Work実装引継ぎ｜共通財政 黒字処分の最小実装（Claude、2026-12-09）

追加調査・全面再実装は不要な粒度にした。参照コードは実行検証済み（`Results/Verification.json` 17項目合格、全再実行2.3秒で同一バイト）。Owner判断項目は §7。

## 1. 変更方針（既存固定成果は変えない）
- **新規ファイル1本＋ドライバ1本。既存Python（C4_Fiscal.py、Household.py、Stage.py等）は変更しない。** 既存の `gfs/<経路>_COMMON_05_<政策>/Annual.csv`（CENTRAL行・GENERAL_GOVERNMENT行）を読む後処理。
- 既定はOFF（呼ばなければ現状と同一）。ONでも別CSVにのみ出力し、既存Annual/C5/固定出力の列・値は変えない。
- 参照: `Code/Fiscal_Overlay.py`（`simulate()` が中核、約110行）、`Code/Run_Overlay.py`（全ユニット実行）、`Code/Verify_Fiscal.py`（検証）。そのまま移植可能。

## 2. 変更点と入力
| 入力（CENTRAL行の列） | 用途 |
|---|---|
| `conditional_balance` | B_t（固定）。一次収支・利払は変更しない |
| `conditional_opening_debt` / `conditional_opening_assets` | 固定の期首ストック（動的利払の差分基準、D0/A0） |
| `conditional_interest_paid` / `conditional_interest_received` | 利率 r=支払/期首債務、利回り y=受取/期首資産（固定値で全期間一定） |
| `conditional_new_issuance_cap` | 純新規発行の上限（29.584兆円/年） |
| `conditional_debt` | 固定債務（照合用） |
| `nominal_gdp` | 対GDP比 |

GGスコープ（実験）は GENERAL_GOVERNMENT 行を同様に読む（r・yは中央の値）。

## 3. 式（期首残高基準、同年循環なし）
```
B_t   = Bfix_t - (r'·D_open - r·Dfix_open) + (y·A_open - y·Afix_open)      # 動的のみ。固定利率の会計重ねでは B_t = Bfix_t
B<0:  need=-B。資産先行: draw=min(need, A_open-A0)。issue=min(need-draw, cap)。uncovered=残り
B>0:  redeem=min(s·B, D_open)。asset_add=B-redeem（余剰は資産へ。strictなら未配分）
D_close=D_open+issue-redeem ; A_close=A_open+asset_add-draw ; net_debt=D_close-A_close
unallocated_cash = B + issue - redeem + draw - asset_add   (>0 未処分黒字, <0 未充当赤字)
```
元本のみ。総発行・借換は満期データ無しのため出さない（純資金調達 = issue−redeem）。r' = r + shift（金利感度、実験）。

## 4. モード（`VARIANTS`）と固定制御
- `A_DEFICIT_ONLY`（現行）、`A_FIXED_INTEREST`: 固定 `conditional_debt` と一致しなければならない（受入れ試験1）。
- `B_REDEEM_ALL`、`B_STRICT_NO_EXCESS`、`C_ASSETS_ALL`、`D_SPLIT_25/50/75`（割合は実験）、`*_RATE_P1/P2`（金利±、実験）、`*_FIXED_INTEREST`（会計重ね）。
- 動的と固定利率会計重ねを区別して出す。どちらもGDP・税・一次支出は不変。マクロ再計算とは呼ばない。

## 5. 最小テスト（そのまま `Verify_Fiscal.py` に実装済み）
1. A_FIXED_INTEREST の `debt_close`/`assets_close` が固定と一致（810行、<1e-6）
2. 期首＋取引＝期末（債務・資産）、収支→純金融取引、純債務恒等、期首＝前期末
3. 償還・資産取得と借入・取崩の同年排他、債務≥0、資産≥初期値
4. 境界: 黒字・赤字・ゼロ・債務ゼロ（余剰→資産）・余剰（償還→資産）・strict・資産不足（蓄積分のみ取崩）・上限拘束（未充当）・同年循環なし
5. セクター加法性（PB・条件付き収支）、連結消去定数、政府間移転消去
6. N3内部勘定恒等式（SFA込み）
入力照合: `Verify_Inputs_Against_Fixed.py`（固定C4.2 AnnualのPB・条件付き債務・条件付き収支と一致）。

## 6. 実行手順
`sh Code/Run_All.sh <C4.2 runtime dir> <資本復旧固定dir> <C4.2固定dir> <出力dir>`（2.3秒）。C4.2ランナーは `Launch.py` 後に残る `runtime/COMMON_CELL|COMMON_FLAT|NONE/{gfs,traces}` を読む。ランナー再実行は約565秒（並列2）。

任意の統合パッチ `Code/Reference_C4_Fiscal_Central_Columns.diff`: `C4_Fiscal.py` の年次行に中央スコープ7列を追加（`patch --dry-run` で適用確認、`py_compile` 合格）。**エンドツーエンド実行は未実施。Annual CSVの列が増え固定バイト比較が変わるため、フラグ化するか使わない（後処理方式を推奨）。**

## 7. 未接続・Owner判断
- 黒字の処分方法（償還/資産/割合）はOwner判断。D割合は根拠データ無しの実験値。
- N3内部勘定との併用禁止。(i) 共通勘定の候補に置換し内部は参考、または (ii) 増分のみ（`max(B − 内部償還 − 内部資産積立, 0)`）のどちらか（Owner判断）。
- 年金基金運用益の振替相手方はOPEN（DOMESTIC_TRANSFER不採用）。本実装は基金を扱わない。
- 内部勘定と共通GFSのPB差（累計約928兆円）の原因は未特定。解消せずに統合すると不整合が残る。
- 実債務・満期・総発行・SFAは未接続。上限29.584兆円の妥当性は未検証（SQ/Fで未充当が累積）。
- 金利水準（0.706%）はMOF試算（約1.2〜2.1%）より低く、感度±1/2ppを併記。校正は未実施。

## 8. C4.3と同一Workチャットでの順次実装の見解
可能で、無理な統合は不要。理由: (1) 本件は**GFS年次行の後処理**で、C4.3が触る世帯側（Household.py/Plan.py/配分・現金源泉）と読み書きの接点が無い。依存は「C4.2固定のGFS行を読む」だけで、C4.3の完了を待たない。(2) 追加は新規ファイル2本（約180行）と検証で、既存ファイルは変更しない。差分は小さく、レビューゲートを分けやすい。(3) 注意点は出力スキーマの共有のみ。C4.3が `Annual_*.csv` に列を足す場合、本実装の入力列（上表）と衝突しないこと、固定バイト比較が別々に取れること。順序はどちらが先でもよいが、**コミット・検証を2段階に分ける**（C4.3の固定OFF再現→財政後処理の固定OFF再現）。規模: 財政側は新規約180行＋検証スクリプトで、C4.3の変更規模とは独立。
