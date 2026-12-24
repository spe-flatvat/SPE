# 比較UIの入力

UTF-8 JSON、schema 1。最上位に schema、date、model、commit、metrics、cases を置く。commit は計算に用いた固定差分の識別子。metrics は指標IDをキーに label と unit を持つ。cases は id、label、policy、scenario、assumption、status、last、stop、annual を持つ。個別ケースが別の固定版の場合は model、commit、date をケースにも指定する。annual は昇順で一意の year と指標ごとの数値または null。stop は最初の未確定年、完走時は null。確定年の追加と既に確定した値の差替えは、このJSONを更新して Build_UI.py を再実行する。

指標は Extract.py に対応原本・列・単位を保持する。年度・政策・シナリオ・版の異なる結果を追加するときは異なるケースIDを用いる。ケース間の差は共通の定義と価格基準を使える指標だけで解釈する。未確定年、欠測、未取得原本は null とし、線や値を補間しない。生CSV、取引別台帳、内部環境記録を比較UIの入力に含めない。
