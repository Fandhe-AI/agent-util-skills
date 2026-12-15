# 適用範囲・必須構成・関連ルール（原文）

`.claude/rules/ruleset-policy.md` の冒頭の説明、strict の規約文、「strict 以外の必須構成」節、「関連ルール」節の原文。rule 本体には要約（必須構成の表は同一）を残している。

`implement-issue-tree` の並列ラン + クライアント側自動マージ（`autoMerge: true`）を成立させるための、
ベースブランチ ruleset の構成規約。ruleset を新規作成・変更するとき（`setup-repo-guards` の実行、
Fandhe-AI 配下リポジトリへの一括適用、required check 名の変更に伴う PUT）に適用する。


`required_status_checks` ルールの **`strict_required_status_checks_policy` は `false`** にする
（classic branch protection の `strict` = 「Require branches to be up to date before merging」も同様）。

`autoMerge: true` を使うリポジトリでは、G0 が実測確認する次の構成が必要になる。
1 つでも欠けると `server-enforcement-missing` / `classic-unsupported` / `issuer-unbound` で
マージせず `blocked` 終端する。

| 項目 | 構成 |
|------|------|
| ruleset のソース | Repository ruleset（`ruleset_source_type == "Repository"`）。Organization 継承は検証不能で辞退 |
| bypass | 全適用 ruleset で `bypass_actors` が空配列 |
| enforcement | `active`（`disabled` / `evaluate` は不可） |
| required status checks | 1 件以上。**PR で必ず実行される** context のみを登録する |
| 発行元束縛 | required check の全エントリに数値の `integration_id` |
| レビュースレッド | `pull_request` ルールの `required_review_thread_resolution: true` |
| 外部チェック App | `args.externalChecks` で宣言した context を、その App の `integration_id` 束縛付きで required に含める |

**条件付き実行のチェックを required にしない。** `on.pull_request` に `paths` フィルタを持つ
workflow のジョブは、変更内容によっては起動しない。required に登録すると「Expected」のまま
永久に埋まらず、その PR は恒久的にマージ不能になる。required 候補は「直近の merged PR
すべてで実行されている context」に限る。


- `.claude/rules/verification.md` — ruleset 変更後の確認（実測して証拠を示す）
- `.claude/rules/security.md` — bypass 経路・認証境界の観点
- `.agents/skills/implement-issue-tree/references/automerge-design.md` — G0 の全判定と設計根拠
- `.agents/skills/setup-repo-guards/SKILL.md`（vendored スキル。Fandhe-AI/agent-cli-skills 由来）— ruleset の初期構築手順
