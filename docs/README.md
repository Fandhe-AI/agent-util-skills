# docs/

本ディレクトリはリポジトリの運用メモ置き場である。`skills/` のように `npx skills add` で
導入先へ配布される対象ではなく、本リポジトリを管理する側だけが参照する。

## 索引

| ファイル | 概要 |
|---------|------|
| [skill-network-requirements.md](skill-network-requirements.md) | `skills/` 配下の自前スキルのネットワーク・sandbox 実行要件 |
| [actions-usage-dashboard-field-test.md](actions-usage-dashboard-field-test.md) | actions-usage-dashboard を実 org に通した実測記録（未検証事項と後続手順つき） |
| [repo-structure-details.md](repo-structure-details.md) | CLAUDE.md の Repository Structure の詳細原本（スクリプト・テストの契約・vendored 一覧） |
| [context-budget.md](context-budget.md) | context 予算規約（`.claude/rules/context-budget.md`）の根拠・予算ごとの実測・現状の超過・測り方 |
| [agents/](agents/) | agent の本文から移した報告書式（`skill-reviewer/`・`security-auditor/` の `report-format.md`）。agent 本文が「いつ読むか」を指す。常時ロードされない |
| [rules/](rules/) | `.claude/rules/` から移した規約の詳細（`security/`: OWASP の表・秘密情報の検出コマンド・コマンドインジェクションの例・SSRF の禁止アドレス・フック回避禁止〔`hook-bypass.md`〕、`ruleset-policy/`: strict の理由・補償策の実測記録・一括更新後の検証手順、`verification/`: 完了宣言の例と関連ルール）。常時ロードされない |

## ガード検証

本節は setup-repo-guards 導入時の CI ガード検証 PR で追加した（codex-review・必須チェック報告・squash merge 限定・スレッド解決必須の実測確認）。
