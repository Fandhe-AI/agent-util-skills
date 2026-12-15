---
description: >
  implement-issue-tree の並列ラン・クライアント側自動マージを成立させるための
  ブランチ ruleset 構成規約。strict は必ず false・required check への
  integration_id 束縛・bypass_actors 空・一括更新後の strict / bypass_actors /
  integration_id 残存の 3 軸検証と classic branch protection の別枠検証を定める。
paths:
  - ".github/workflows/**"
  - ".agents/skills/setup-repo-guards/**"
  - ".agents/skills/implement-issue-tree/**"
  - ".claude/skills/setup-repo-guards/**"
  - ".claude/skills/implement-issue-tree/**"
  - "docs/rules/ruleset-policy/**"
applies_to: setup-repo-guards, implement-issue-tree, ruleset を変更する全作業
---

# ブランチ ruleset 方針

`implement-issue-tree` の並列ラン + クライアント側自動マージ（`autoMerge: true`）を成立させるベースブランチ ruleset の構成規約。ruleset の作成・変更（`setup-repo-guards` の実行・一括適用・required check 名の変更に伴う PUT）で適用する。

詳細は `docs/rules/ruleset-policy/`（見出しを grep して必要な節だけ読む）: `strict-rationale.md`／`required-config-and-related.md`（適用範囲・必須構成・関連ルールの原文）／`compensation-measurements.md`／`bulk-update-overview.md`・`bulk-update-procedure-a.md`・`bulk-update-procedure-b.md`・`bulk-update-judgement.md`（3 軸検証の原文・コマンド・判定表・復旧）。

## strict は必ず false にする

`required_status_checks` ルールの **`strict_required_status_checks_policy` は `false`** にする（classic branch protection の `strict` も同様）。

**Why:** `true` だと 1 件マージするたびに他の open PR が「base が古い」で `BLOCKED` になり、並列ラン（`parallel >= 2`）が収束しない。strict は鮮度の制御で、bypass 不能性（G0 の主張）の要件ではない。

**How to apply:**

- 作成・更新では `strict_required_status_checks_policy: false` を明示する。
- PUT は `required_status_checks.parameters` を丸ごと置換する。`required_status_checks` 配列（各エントリの `integration_id` 束縛を含む）を保存して strict だけを変更する。束縛を落とすと G0 (v-b) が `issuer-unbound` で辞退し、自動マージが全リポジトリで止まる。
- strict = false で残るのは、古い base で成功したチェックのままマージされる意味的コンフリクトだけ（テキストコンフリクトは merge-exec が `CONFLICTING` で止める）。**ラン完了後に base の CI が green であることを確認**して補う。**この補償は、マージ先ブランチへの push で CI が起動するリポジトリでのみ成立する**（`.agents/skills/implement-issue-tree/references/automerge-design.md`「補償策の成立確認（base CI プローブ）」）。
- 「古い base で通る」を理由に strict を戻さない。
- PUT 後は必ず「一括更新後の検証（3 軸 + classic BP）」節を実行し、strict 以外が落ちていないことを実測する。

### 補償策が成立しないリポジトリ（実測記録）

2026-08-17 に測った 5 リポジトリは、既定ブランチの head に `push` の run が 0 件で補償策不成立だった（4 リポは `push:` トリガの workflow が無く、1 リポは `paths` フィルタ付きで起動しなかった）。`autoMerge: true` は非推奨で、使うなら `automerge-design.md` の「不成立時の扱い（3 択・順に推奨）」の 3. を必須とする。開始・再開のたびに再測する。リポジトリ別の判定・注記は `compensation-measurements.md`。

## strict 以外の必須構成（自動マージ opt-in 時）

`autoMerge: true` を使うリポジトリでは、G0 が実測確認する次の構成が必要。欠けると `server-enforcement-missing` / `classic-unsupported` / `issuer-unbound` でマージせず `blocked` 終端する。

| 項目 | 構成 |
|------|------|
| ruleset のソース | Repository ruleset（`ruleset_source_type == "Repository"`）。Organization 継承は検証不能で辞退 |
| bypass | 全適用 ruleset で `bypass_actors` が空配列 |
| enforcement | `active`（`disabled` / `evaluate` は不可） |
| required status checks | 1 件以上。**PR で必ず実行される** context のみを登録する |
| 発行元束縛 | required check の全エントリに数値の `integration_id` |
| レビュースレッド | `pull_request` ルールの `required_review_thread_resolution: true` |
| 外部チェック App | `args.externalChecks` で宣言した context を、その App の `integration_id` 束縛付きで required に含める |

**条件付き実行のチェックを required にしない。** `on.pull_request` に `paths` フィルタを持つ workflow のジョブは起動しないことがあり、「Expected」のまま埋まらず PR が恒久的にマージ不能になる。required 候補は「直近の merged PR すべてで実行されている context」に限る。

## 一括更新後の検証（3 軸 + classic BP）

**必須構成の表の代替ではなく、その上に重ねる最小回帰スイープ。** 一括 PUT・check 名変更に伴う PUT・`setup-repo-guards` の一括適用のたびに実行する。PUT で `integration_id` 束縛が黙って落ちると、G0 (v-b) が `issuer-unbound` で辞退して自動マージが**静かに**止まる。**strict** / **`bypass_actors`** / **`integration_id` 残存**の 3 軸で実測し、classic BP の `strict` は手順 B で別枠に掃く。既定ブランチ名は `defaultBranchRef` から解決し、`main` に決め打ちしない。

### 手順 A: 全 branch ruleset のスイープ

PUT した 1 件だけを見ず、`GET /repos/{o}/{r}/rulesets` で branch target の全 ruleset を列挙して掃く。`source_type` で repo 側・org 側のエンドポイントを振り分け（org 継承を repo 側で引くと 404 で clean に見える）、`total` と `unbound` を併記する（`bulk-update-procedure-a.md`）。

### 手順 B: classic branch protection を別枠で掃く

`/rulesets` 系は classic を返さない。存在確認は終了コードでなく HTTP status で行い、403 等は判定不能で green に倒さない（`bulk-update-procedure-b.md`）。

### 判定表・復旧

green 条件: ruleset の strict が `false`（classic は `false` か未設定）／全 branch ruleset の `bypass_actors` が `0`／`unbound` が空かつ `total >= 1`／classic BP は未設定（404）または strict false + `app_id` 束縛あり。`total == 0` は required check 未設定（失格）で、「未束縛 0 件」と混同しない。未束縛を検出したら、required checks を GitHub App 発行の check-run に統一し、`GET` した JSON の `required_status_checks` だけを差し替えて PUT する。表の全文は `bulk-update-judgement.md`。

## 関連ルール

`./verification.md`・`./security.md`・`.agents/skills/implement-issue-tree/references/automerge-design.md`（G0 の全判定）・`.agents/skills/setup-repo-guards/SKILL.md`（初期構築手順）
