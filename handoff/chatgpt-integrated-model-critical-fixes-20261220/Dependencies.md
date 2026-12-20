# 固定依存

| 用途 | Commit |
|---|---|
| 依頼書 | `d6aa7431732a293a37a18e10b345afcb6f1c1416` |
| 銀行・中銀統合とSQ固定対照 | `73bc878fe4c00d0fda068fac2730950023f0463f` |
| Claude横断評価・Interface・Defects | `0bdf12b3a2782ad640d001abbd2d1d2a68a5cb2f` |
| 債権債務統合 | `8d64c5347aeddfacff22c8b8e914b1f322be17fe` |
| 家計統合 | `ef1519c27b742180138c824f91d44868f60ff653` |
| 銀行信用統合 | `fc3ce4a7a2b8713fa0028c2f9160fd8c91f31a4d` |
| 一次統計 | `6d68061c02e6774647d1feda4aee35e91d0ce673` |
| M21保存基準 | `2d168a8bc17e6879d3fa1614e0159568514729c6` |
| B12-12アンカーと固定対照 | `2812582f56f0e9e2cf564cf3c00732934c14c6db` |
| SQ財政構成 | `f6861604ce1107a42247b6407b877f704798c744` |
| 財政資金使途 | `656fe2b9e686e22bab3de449dbafb20c69a61ca7` |
| 人口・労働 | `9dcf953e949593e773bab906eb72577f0efec73e` |

固定Workの配布物を同commitのSHA256SUMSで照合。実行用stageは固定WorkのStage.shで組み立てた結果と照合した。先行依存の全件再監査は実施せず、固定Workの入力照合と各ランチャーの検証を継承した。
