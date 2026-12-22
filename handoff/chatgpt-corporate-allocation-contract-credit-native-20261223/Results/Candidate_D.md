# 候補Dの適格性

実行条件の C1/L3 は AgentYear.evaluate で credit_choice["bank"] を反復の対外銀行枠目標に使う。NativeExternal は同じ反復枠を非負化し、既存ROW債権の購入限度と突き合わせる。NativeCredit は当年の銀行保有対外回収を現金ネットから控除し、信用・引当・資産配分へ接続する。NativeExternal.bank_quote は choice 無効時の別経路であり、当該条件の目標と交換できない。反復未知数を決済後の量へ無条件に置き換えた場合の同値性は未確認。候補D・A+Dは限定STOP。
