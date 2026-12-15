# 一括更新後の検証（3 軸 + classic BP）の趣旨（原文）

`.claude/rules/ruleset-policy.md` の「一括更新後の検証」節の導入部を原文のまま移した。

**この節は「strict 以外の必須構成」表（7 項目）の代替ではない。** 複数リポジトリへの ruleset
一括 PUT、required check 名変更に伴う PUT、`setup-repo-guards` の一括適用のたびに、7 項目表の
上に重ねて実行する**最小回帰スイープ**である。`PUT /repos/{o}/{r}/rulesets/{id}` は
`required_status_checks.parameters` を丸ごと置換する仕様のため、strict だけを変更したつもりでも
`integration_id` 束縛のような他フィールドが黙って落ち得る。束縛欠落は fail-closed のため危険側
ではないが、G0 (v-b) が `issuer-unbound` で辞退して自動マージが**静かに**止まる。strict と
`bypass_actors` の 2 軸だけを見ていると、この停止が「全 green」に見えてしまう。

3 軸で実測する: **strict** / **`bypass_actors`** / **`integration_id` 残存**。加えて classic
branch protection の `strict` も本ファイル冒頭の適用範囲に含まれるため、手順 B で別枠に掃く。

既定ブランチ名を `main` に決め打ちしない。`gh repo view` の `defaultBranchRef` から解決する。
