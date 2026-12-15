# 一括更新後の検証の判定表と未束縛検出時の復旧（原文）

`.claude/rules/ruleset-policy.md` の「判定表」「未束縛検出時の復旧」を原文のまま移した。

| 軸 | green 条件 | fail 時に起きること |
|----|-----------|-------------------|
| strict | ruleset `false` / classic `false` or `none` | 並列ランが収束せず自動マージが実質停止 |
| bypass_actors | 全 branch ruleset で `0` | G0 が `server-enforcement-missing` で辞退 |
| integration_id 残存 | `unbound` が空、かつ `total >= 1` | G0 (v-b) が `issuer-unbound` で辞退し**静かに**自動マージ停止 |
| classic BP | 未設定（404）、または設定ありで strict false + `app_id` 束縛あり | classic のみのリポは `classic-unsupported` で辞退 |

`total == 0` は「未束縛 0 件」ではなく required check 未設定（7 項目表の失格状態）。空配列の
`join` で両者を混同しない。403 等の判定不能ステータスは green に倒さず「判定不能」と記録する。

### 未束縛検出時の復旧

required checks を GitHub App 発行の check-run に統一し、ruleset へ `integration_id` を設定して
PUT し直す。PUT は `GET` した ruleset JSON の `required_status_checks` パラメータのみを差し替えて
送る（既存の「How to apply」の記述と同じ手順。丸ごと新規オブジェクトを組み立てて送らない）。
