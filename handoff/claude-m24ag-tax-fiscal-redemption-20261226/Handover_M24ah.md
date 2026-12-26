# M24ah への引継ぎ（累積統合・30年実計算・比較UI・独立検算用固定納品）

## 統合候補の固定設定

- 基準：M24af の SQ（`AF_CQ`）・F（`AF_CF`）・N3（`AF_CNI`）の設定行。全行は `Config/Jobs.txt`。
- 追加候補（未採用）：`SPE_GOV_SURPLUS_REDEEM=M1` を SQ・F・N3 に共通で指定。
- N3法人率：`SPE_N3_CORP_RATE` は未指定（21.8%）を基準に残し、`DIRECT20` と `STAT_RATIO` を感度として併記するのを勧める。
- 借換台帳：`SPE_DEBT_ROLL=ON` は他の結果を変えない。
- 入力：`Common_Base_Input_IO2020_M24e.csv`（sha256 `deebafe6fa9aa41fabf8cbffa7bef90217c06af5b9a839eeb38e2e1f41819b36`）。

## 依存・排他

- 償還切替は政府市場の経路が必要。`SPE_F_REPAY`、`SPE_F_REBATE` と併用不可。
- `SPE_F_REBATE` を将来使う場合は、共通償還と同じ現金を二度使わない順序を先に定める必要がある。
- N3法人率は N3 かつ共通法人税機構でのみ指定可。
- M24ae の数量上限修正（`SPE_SUPPLY_BASIS=VOLUME`）は維持。

## 正式施策と診断仮定

`Basis/Tax_Base_Mapping.md` のとおり。所得課税、法人20%、償還規則はいずれも診断で、正式実装ではない。

## Owner裁定があると作業が絞れる点

1. 共通償還（M1）を M24ah の主系列に入れるか、感度に置くか。
2. N3法人20%を実現負担率と読むか、法定実効税率と読むか。
3. N3の「所得控除の廃止」に給与所得控除を含むか。

## 残存・FAIL・無効

- 未接続の一覧は Report 8節。
- `AG_RN0`（手元資金ゼロ）は停止。使わない。
- 最初の `AG_RN1` 試走は不備で停止し、修正後に再実行した。
- M24y の無効13ケースは引き続き使わない。
- M24af の限定STOP、M24ad の取得率2.9%の分子未確認は維持。

## 独立検算の入口

2026-12-27 00:00 GMT（09:00 JST）以降。`Reproduce.md`、`Results/Raw_Run_Hashes.csv`、`Code/analyze.py`。自己検査を独立検算とは扱わない。
