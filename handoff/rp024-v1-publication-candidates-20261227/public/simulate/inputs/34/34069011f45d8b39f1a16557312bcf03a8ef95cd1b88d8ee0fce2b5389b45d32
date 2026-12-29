# Work 実装引継ぎ: 共通財政運営・国債発行制約フレーム (DRAFT 20261210)

Status: OWNER-AUTHORIZED / LIMITED INDEPENDENT ANALYSIS AND EXECUTION / NO FORMAL ADOPTION. 実装は Owner 決定後。**既定は OFF(現行 OFF_FIXED=29.584名目一定)で、既存結果を変えない**。係数は未較正。

## 1. 推奨と代替
- 推奨(第一候補): `REGIME`(平時比率 6.569993%、危機比率 10.391385% を当年名目GDPに乗じる。危機判定=前年の固定R0バックログ>0)。本計算の3経路では `REF_FY21` と実質同一。
- 代替: `GDP_LINK`(k0=29.584/600=0.0493068)、`REF_FY21`(10.391385%)。感度: `REF_FY19`、`REF_FY20`(20.146329%)。
- 常時併記の診断: `CAPOFF`(cap無し必要額・債務・純利払い)。発行制約ではなく診断。
- 名目室超過の処理: `ITERATE`(推奨)、代替 `BUFFER`(10%)。`LAG` が既定=現行。
- F付録§6-G(約120兆円・1.7倍)は強制capにしない。cap倍率感度(1.7)として全政策に同じに適用するのみ。

## 2. 式
- 単一フレームのcap: FIXED `cap_t=29.584*m`; GDP_LINK `k_gdp*GDP_t*m`; REF_x `ratio_x/100*GDP_t*m`; REGIME `(ratio_crisis if backlogR0_(t-1)>0 else ratio_normal)/100*GDP_t*m`; CAPOFF `inf`。`GDP_t` は当該実行の当年名目GDP(平時の会計後処理では各経路の固定名目GDP)。`m` はcap倍率(既定1.0)。
- 復興資金室: `room_t=max(0, cap_t − need_bg_(t−1) − drag_(t−1)·flag)`。`flag`=R2なら1、R1なら0(**cap倍率mとは独立のパラメータ**)。
- 実質化: `funded_public_real_t = room_t / deflator_t`。`deflator_t` は LAG=前年背景デフレータ、CURRENT_BG=当年背景、BUFFER=LAG×(1+b)、ITERATE=実デフレータの反復最大値(`iterate_max`=6)。
- 作業上限: `work_t=min(need_t, physical_limit(=7 資材/10 人員は固定), funded_public_real_t/(cost_per_repair·public_share))`。
- 検査: `public_purchase_nominal_t ≤ room_t`(許容1e-9)。超過は `excess_nominal` に記録し、`nominal_room_ok=0`、`converged=0` で隠さない。
- 資金勘定(中央条件付き): `D_run_open=D0+Σ run issuance`; `B_t=−need_run_t−(r+shift)·D_frame_open_t+r·D_run_open_t`; `need_t=max(0,−B_t)`; `issue_t=min(need_t,cap_t)`; `uncovered_t=need_t−issue_t`; `D_frame_close=D_frame_open+issue_t`。黒字年は未配分(現行OFF)。公的資金は1回だけ数える(`need_run` に復興購入を含み、二重に加算しない)。
- 外生金利感度: `shift_pp∈{0,1,2}` を借入利率にのみ加算(期首残高全額に即時適用=上限寄り)。内生金利と別物。

## 3. 接続点
| 目的 | 場所 | 内容 |
|---|---|---|
| 平時の年別cap | `Code/Fiscal_Overlay.py` `simulate(..., cap, ...)`(L43)と `Code/Peacetime_Frames.py` `simulate_cap(d,caps,shift)` | `cap` を年別リストに拡張(定数リストは既存と差0) |
| 復興のcap | `Code/Run_Recovery_Frames.py` `cap_at(lag)`(L123) | フレーム別cap。`evaluate(rooms,defl)`(L150)=デフレータ候補、反復はL214 |
| GFS積分 | SQ財政完成 `Run.py` L316–317 `cap=new_cap if ...; issued=min(cap,need)` | `new_cap` をフレーム別年別capへ。既定は定数 |
| 設定 | `Code/Frames_Settings.json` | モード表(frame, multiplier, lagged_crisis_drag, deflator) |

## 4. 設定項目(Settings 追加案、既定値)
`fiscal_issuance_frame`=`OFF_FIXED`; `cap_nominal_trn`=29.584; `k_gdp`=0.0493068; `ratio_normal_pct`=6.569993; `ratio_crisis_pct`=10.391385; `ratio_stress_pct`=20.146329(感度のみ); `cap_multiplier`=1.0; `recovery_deduct_crisis_drag`=false(R1); `deflator_mode`=`LAG`; `deflator_buffer`=0.10; `iterate_max`=6; `rate_shift_pp`=0。
**排他条件**: `fiscal_issuance_frame` は1つだけ。R1/R2は排他。`deflator_mode` は1つ。CAPOFFは診断で他の制約と併用しない。発行からGDPへの直接効果の式は置かない。
**未較正**: k_gdp、各比率、危機指標、buffer、iterate許容、cap倍率1.7。

## 5. 入力列・単位・期首期末規約
- 入力: 中央GFS(`conditional_opening_debt`, `conditional_interest_paid`, 条件付き収支)、名目GDP、背景デフレータ、固定R0バックログ(CAPOFF実行の `backlog_real_trn`)。単位は兆円(名目)・兆円実質。
- 期首残高に金利を適用、期末=期首+その年の純発行。cap判定は当年の必要額、REGIMEの危機指標は**前年末**のバックログ。

## 6. 出力(専用パス、既存を上書きしない)
| 相対パス | 行数 | 完全キー |
|---|---:|---|
| `Results/Peacetime_Frames_Annual.csv` | 6,480 | series(2),condition,path,policy,frame(6),shift_pp(3),year(2026–2055)。条件×経路は A-NEGATIVE_M05, C-NEGATIVE_M05, C-BASE_1PCT の3つ |
| `Results/Peacetime_Frames_Summary.csv` | 216 | series,condition,path,policy,frame,shift_pp |
| `Results/Recovery_Runs/Annual.csv` | 5,400 | condition,path,policy,mode(20),year |
| `Results/Recovery_Runs/Summary.csv` | 180 | condition,path,policy,mode |
| `Results/Recovery_Frame_Accounts_Annual.csv` | 8,100 | condition,path,policy,mode,shift_pp,year |
| `Results/Recovery_Frame_Accounts_Summary.csv` | 270 | condition,path,policy,mode,shift_pp |
| `Sources/Primary_Source_Table.csv` | 136 | id |
本実装では上記と同じ形で、Work側の専用ディレクトリ(例 `Results/Common_Fiscal_Frames/`)に出力し、固定結果のファイルへは書かない。

## 7. 受入れ時の確認(Work側)
(1) `OFF_FIXED` で既存Work出力と固定列が文字列一致(本計算では R1_CAP1・R2_CAP17 が22,140セル全一致)。(2) `CAPOFF` が固定R0を再現。(3) 修復量がcap倍率・控除・CAPOFF上限で単調。(4) `ITERATE` で `nominal_room_ok=1`、全ジョブ収束。(5) 勘定の恒等式(`need=issue+uncovered`)とcap遵守。(6) 行数・キー一意。いずれも `Code/Verify.py` に実装済み。

## 8. Owner判断事項と限界
`Report.md` §10・§11 参照。総発行・満期梯子・内生金利・現金主義は未接続。実債務・市場消化能力の検証済み推計ではない。
