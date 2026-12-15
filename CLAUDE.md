# CLAUDE.md

This file provides guidance to Claude Code（claude.ai/code）when working with code in this repository.

## Overview

Claude Code・Codex・OpenCode・Hermes Agent・Gemini CLI・Muse Code で使えるユーティリティスキル集。[Fandhe-AI/agent-cli-skills](https://github.com/Fandhe-AI/agent-cli-skills) から `create-html-report`（自己完結 HTML レポート生成）と `setup-firebase-hosting`（Firebase Hosting 公開環境構築）の 2 スキルを移設し、加えて `create-pitch-deck`（企画提案スライド生成）、`create-design-doc`（UI/UX 設計資料生成）、`setup-github-pages`（GitHub Pages ドキュメントサイト構築・更新）、`actions-usage-dashboard`（org の Actions 利用分数を日次集計し Dashboard 型 Artifact で可視化）、`secure-fill`（ログイン情報・カードを暗号化して保管し、値を LLM に見せずに CDP でフォームへ入力）を新規開発して、合わせて 7 スキルを本リポジトリで独立管理する。開発ワークフロースキル（agent-cli-skills）と参照スキル（agent-reference-skills）は vendoring で取り込み、消費専用として扱う。インストールは [vercel-labs/skills](https://github.com/vercel-labs/skills) CLI を使用する。

## Repository Structure

> ツリーの各行は 1〜2 行の要約に留める。スクリプト・テストの詳細は references と [docs/repo-structure-details.md](docs/repo-structure-details.md) に書き、ファイル冒頭コメントは役割・契約の要約だけにする（update-docs・docs-writer も同じ）。

```text
skills/                               -- 本リポジトリが上流ソースとして管理する 7 スキル（各ディレクトリに SKILL.md）
  create-html-report/
    references/                       -- chart 選定・レポート設計・spec schema・a11y/セキュリティ規約
    samples/                          -- report spec の JSON 例（comparison / gantt / time-series）
    scripts/                          -- render_report.py（spec→HTML）、validate_report.py（25 項目検証）
  setup-firebase-hosting/
    references/                       -- 詳細（bootstrap-script・site-config・deploy-workflow・troubleshooting・decision-background・version-pin）
    scripts/                          -- bootstrap-firebase.sh（GCP/Firebase 環境構築スクリプト）
    tests/                            -- firebase-tools 固定・SA 鍵削除範囲・403 全権限検査の回帰テスト
  create-pitch-deck/
    references/                       -- deck-spec.md・concept-brief-schema.md（create-design-doc と共有）
    samples/                          -- deck spec の JSON 例（screens/ に埋め込み用サンプル画像）
    scripts/                          -- build_slides.py（spec→HTML）、validate_slides.py（Playwright 検証・PNG 撮影）
  create-design-doc/
    references/                       -- design-doc-structure.md・wireframe-guidelines.md・concept-brief-schema.md（create-pitch-deck と共有）
    templates/                        -- flow-diagram・wireframe・storyboard の HTML 雛形
    scripts/                          -- capture_screenshot.py（PNG 撮影）、check_overflow.py（レイアウト崩れ検証）
  actions-usage-dashboard/
    references/                       -- data-sources.md（API 項目と出力列の対応・換算式・権限・終了コード）
    templates/                        -- dashboard/index.html（数値を持たない Dashboard 型ページ雛形）
    scripts/                          -- fetch_billing.py・fetch_jobs.py（日次行の取得）、summarize.py（要約）、build_dashboard.py（Artifact 用 JSON）、_common.py（共通。build_dashboard は一部を複製しテストで一致検査）
    tests/                            -- Python 回帰テスト・dashboard-template.test.mjs（雛形検証）・fixtures/（合成データ）
  setup-github-pages/
    references/                       -- site-format・scaffold-reference・update-flow・update-recovery・local-build・maintenance・operation-notes・troubleshooting
    templates/                        -- FF_REV・pages.yml・nav.toml・index.md・rust-toolchain.toml 雛形
    scripts/                          -- build-local.sh・check_repo.sh・update-snapshot.sh・check_site.py・scaffold.py・_common.py
    tests/                            -- rev-pin.test.mjs（FF_REV 固定・テンプレート整合）・test_rebrand.py（回帰テスト）・fixtures/
  secure-fill/
    references/                       -- threat-model.md（守れること・守れないこと・運用の注意）
    scripts/                          -- secure_fill.py（add / list / rm / fill。暗号化保管・CDP で値を設定）、requirements.txt
    tests/                            -- test_secure_fill.py（回帰テスト。標準ライブラリのみ）
.agents/skills/                       -- vendored スキル 31 件（消費専用・npx skills update で同期・直接編集しない。一覧は Current Skills）
skills-lock.json                      -- vendored スキルの source・skillPath・computedHash 台帳
.claude/
  agents/
    research/
      skill-explorer.md               -- skills/ 横断調査・読み取り専用（Sonnet）
      sub-investigator.md             -- gh/git/CLI/hook 失敗調査（Sonnet）
      reference-researcher.md         -- 公式ドキュメント調査（Sonnet）
    author/
      skill-author.md                 -- skills/<name>/SKILL.md 作成編集（Sonnet）
      agent-author.md                 -- .claude/agents 作成編集（Sonnet）
      rules-author.md                 -- .claude/rules 作成編集（Sonnet）
      docs-writer.md                  -- CLAUDE.md/README 一覧・ツリー更新（Haiku）
    quality/
      skill-reviewer.md               -- SKILL.md 品質レビュー・読み取り専用（Sonnet）
      security-auditor.md             -- OWASP 監査・読み取り専用（Sonnet）
      frontmatter-linter.md           -- frontmatter/symlink 機械検証（Haiku）
      plan-verifier.md                -- 計画検証・読み取り専用（Sonnet）
      test-runner.md                  -- テスト実行・証拠付き報告・読み取り中心（Haiku）
  rules/
    delegation.md                     -- 委譲の原則（調査・設計フェーズ）
    delegation-impl.md                -- 委譲マッピング（作成・編集フェーズ）
    skill-authoring.md                -- スキル著作規約
    agent-authoring.md                -- エージェント著作規約
    conventional-commits.md           -- Conventional Commits 詳細規約
    security.md                       -- セキュリティチェック規約
    japanese-style.md                 -- 日本語スタイルガイド
    dotclaude-via-temp.md             -- .claude/ 操作時の一時ディレクトリルール
    description-style.md              -- description 著作スタイル
    reference-template.md             -- reference 型スキルの書式規約
    code-comment-style.md             -- コード内コメント・ドキュメンテーションコメント規約
    tool-neutral-skills.md            -- 6 ツール中立のスキル本文規約（委譲・確認・引数・sandbox 節・同梱スクリプトは SKILL_DIR から実行・静的検査）
    verification.md                   -- 完了ゲート規約（証拠なき完了宣言の禁止・5段階検証）
    debugging.md                      -- 根本原因デバッグ規約（修正前の原因調査・3回失敗でエスカレーション）
    out-of-scope-tracking.md          -- スコープ外事項の追跡規約（承認前の自動 Issue 化禁止）
    ruleset-policy.md                 -- ブランチ ruleset 方針（strict=false・integration_id 束縛・一括更新後の検証）
    github-actions.md                 -- GitHub Actions のキャッシュ方針（保存は main だけ・ルートの lockfile だけをハッシュ）
    context-budget.md                 -- context 予算規約（サイズ上限）
  workflows/
    implement-issue-tree.js           -- symlink: ../skills/implement-issue-tree/scripts/implement-issue-tree.js
  skills/                             -- skills/ と .agents/skills/ へのシンボリックリンク集約
    create-html-report                -- 自前スキル（symlink: ../../skills/create-html-report）
    setup-firebase-hosting            -- 自前スキル（symlink: ../../skills/setup-firebase-hosting）
    create-pitch-deck                 -- 自前スキル（symlink: ../../skills/create-pitch-deck）
    create-design-doc                 -- 自前スキル（symlink: ../../skills/create-design-doc）
    setup-github-pages                -- 自前スキル（symlink: ../../skills/setup-github-pages）
    actions-usage-dashboard           -- 自前スキル（symlink: ../../skills/actions-usage-dashboard）
    secure-fill                       -- 自前スキル（symlink: ../../skills/secure-fill）
    create-skill/                     -- リポジトリ管理スキル（実ディレクトリ、sample/ に SKILL 雛形）
    create-agent/                     -- リポジトリ管理スキル（実ディレクトリ、sample/ に Agent 雛形）
    (他 create-commit / contribute-skill 等は .agents/skills/ への symlink)
  settings.json                       -- SessionStart hook（リマインダー）・PostToolUse hook（.sh 編集時 shellcheck）
.github/
  workflows/                          -- ci.yml（structure・skill-tests・lint-docs）・ai-review.yml・update-external.yml（日次同期）・main-red-notify.yml
  scripts/                            -- check-skill-structure.sh・check-tool-neutral.sh（6 ツール中立の静的検査）・test_check_tool_neutral.py
  tool-neutral-exclude.txt            -- 静的検査から外すスキル名（既定は空）
docs/
  README.md                           -- docs/ の索引
  skill-network-requirements.md       -- 各スキルのネットワーク・sandbox 実行要件
  repo-structure-details.md           -- Repository Structure の詳細（スクリプト・テストの契約・vendored 一覧）
  context-budget.md                   -- context 予算の根拠と現状
  rules/                              -- .claude/rules から移した詳細（security・ruleset-policy）
AGENTS.md                             -- ai-review が参照するレビュー観点集
```

## 委譲方針（必読）

main の役割は **対話・計画・委譲・報告** に徹する。token を消費する作業（調査・ファイル作成・編集・レビュー）は専門サブエージェントへ委譲する。

詳細（パスベースの切り替え・並列化）は `.claude/rules/delegation.md` と `.claude/rules/delegation-impl.md` を参照。model 配分（Sonnet: 判定・生成、Haiku: 機械的・集計処理、Opus: 複雑な計画立案）は `.claude/rules/delegation.md` の「model 配分戦略」節が正で、エージェントごとの model は下の Sub-agents の表にある。`CLAUDE.md`・`README.md` の作成・編集も作成・編集モード（`delegation-impl.md`）。独立タスクは同一メッセージ内で複数 Agent を起動して並列実行する。

`.agents/skills/` は vendored な消費専用ディレクトリのため、このマッピングの対象外（直接編集しない）。

## Sub-agents

サブエージェントは `.claude/agents/` 配下に `subagent_type: <name>` frontmatter を持つ。`subagent_type: <name>` で呼び出す。

### research/ — 調査系（読み取り専用）

| subagent_type | model | 概要 |
|--------------|-------|------|
| `skill-explorer` | Sonnet | skills/ 横断調査・仕様把握 |
| `sub-investigator` | Sonnet | gh / git / CLI / hook 失敗の調査 |
| `reference-researcher` | Sonnet | 公式ドキュメント・外部仕様の調査 |

### author/ — 作成・編集系

| subagent_type | model | 概要 |
|--------------|-------|------|
| `skill-author` | Sonnet | `skills/<name>/SKILL.md` の作成・編集 |
| `agent-author` | Sonnet | `.claude/agents/` の作成・編集（dotclaude-via-temp 準拠） |
| `rules-author` | Sonnet | `.claude/rules/` の作成・編集（dotclaude-via-temp 準拠） |
| `docs-writer` | Haiku | `CLAUDE.md`・`README.md` の一覧・ツリー更新 |

### quality/ — 品質・検証系（読み取り専用）

| subagent_type | model | 概要 |
|--------------|-------|------|
| `skill-reviewer` | Sonnet | SKILL.md の品質レビュー |
| `security-auditor` | Sonnet | OWASP Top 10 セキュリティ監査 |
| `frontmatter-linter` | Haiku | frontmatter・symlink の機械検証 |
| `plan-verifier` | Sonnet | 計画ファイルの完了検証 |
| `test-runner` | Haiku | テスト実行と証拠付き報告（修正はせず、失敗は sub-investigator へ引き継ぐ） |

## Rules

| ファイル | 対象 | 概要 |
|---------|------|------|
| `delegation.md` | main | 調査・設計フェーズの委譲原則 |
| `delegation-impl.md` | main / author 系 Agent | 作成・編集フェーズの委譲マッピング |
| `skill-authoring.md` | skill-author / skill-reviewer | スキル著作フォーマット・品質基準 |
| `agent-authoring.md` | agent-author | エージェント著作フォーマット・品質基準 |
| `code-comment-style.md` | skill-author / 全 author 系 Agent | コード内コメント・ドキュメンテーションコメント規約（役割・境界・文脈） |
| `conventional-commits.md` | commit / PR 作成時 | Conventional Commits 詳細規約 |
| `security.md` | security-auditor / commit・PR 作成時 | OWASP Top 10 セキュリティチェック基準 |
| `japanese-style.md` | 全 Agent | 日本語スタイルガイド |
| `dotclaude-via-temp.md` | agent-author / rules-author | `.claude/` 操作時の一時ディレクトリルール |
| `description-style.md` | skill-author / skill-reviewer | description 著作スタイル（発火率・長さ・YAML 落とし穴） |
| `reference-template.md` | skill-author | reference 型スキルの reference/*.md と README 索引の書式規約 |
| `verification.md` | skill 修正・レビュー作業全般 | 完了ゲート（証拠なき完了宣言の禁止・5段階検証） |
| `debugging.md` | skill 修正作業 / sub-investigator | 根本原因デバッグ（修正前の原因調査・3回失敗でエスカレーション） |
| `out-of-scope-tracking.md` | 実装系 Agent / implement-issue-tree | スコープ外事項の追跡（承認前に自動 Issue 化しない） |
| `ruleset-policy.md` | setup-repo-guards / implement-issue-tree / ruleset を変更する全作業 | ブランチ ruleset 方針（strict は必ず false・required check の `integration_id` 束縛・一括更新後の 3 軸 + classic BP 検証） |
| `tool-neutral-skills.md` | skill-author / skill-reviewer / `skills/` を編集する全作業 | 6 ツール中立の書き方（委譲・確認と承認・引数・sandbox 節・同梱スクリプトは `SKILL_DIR` から実行）。`check-tool-neutral.sh --strict` による静的検査 |
| `github-actions.md` | `.github/workflows/` を変更する作業 / `skills/` の lockfile を変更する作業 | GitHub Actions のキャッシュ方針（保存は main への push だけ・ルートの lockfile だけをハッシュ） |
| `context-budget.md` | `skills/`・`.claude/`・CLAUDE.md を編集する全作業 | context 予算（SKILL.md・references 各 30 KB、CLAUDE.md 20 KB、paths 無し rules 合計 30 KB、agents 5 KB 目安） |

## Current Skills

### 自前管理スキル（7件・skills/ に配置）

create-html-report, setup-firebase-hosting, create-pitch-deck, create-design-doc, setup-github-pages, actions-usage-dashboard, secure-fill

### リポジトリ管理スキル（.claude/skills/ に配置）

create-skill, create-agent

管理スキルの frontmatter には `metadata.internal: "true"` を付ける（付けないと skills CLI の `--list` と `--all` に出て downstream に誤って配布されるため。新しく管理スキルを足すときも同じにする）。

### vendored スキル（消費専用・.agents/skills/ に配置。編集は上流リポジトリで行う）

- **Fandhe-AI/agent-cli-skills 由来（24件）**: comment-code, contribute-skill, create-commit, create-issue, create-issue-tree, create-plan, create-pr, implement-issue, implement-issue-tree, implement-review, implement-review-pr, init-claude, project-add-items, project-archive-done, project-create-issues, project-init, project-sync-issues, project-update-items, project-view-status, setup-repo-guards, sync-skills-lock, update-claude, update-docs, update-issue-tree
- **Fandhe-AI/agent-reference-skills 由来（7件）**: github-docs, anthropic-claude-code, anthropic-claude-code-extend, openai-codex, hermes-agent, google-gemini-cli, meta-muse-code

vendored スキルは `.github/workflows/update-external.yml` の日次同期で更新される。手元で改修した vendored スキルを upstream へ反映する場合は `contribute-skill` を使う。

## Conventions

### Conventional Commits

全スキルで `type(scope): subject` 形式を徹底する。

- **Types:** feat, fix, docs, refactor, test, chore, style, build, ci, perf
- **Subject:** 72 文字以下、命令形/現在形、日本語可
- **Breaking Changes:** `!` 接尾辞 or body に `BREAKING CHANGE:`

### .claude/ ディレクトリ操作

`.claude/` 配下のファイル作成・編集は `_/dotclaude/` で一時作業し、完了後に `mv` で移動する。`rm -rf _/dotclaude` は禁止（共有ディレクトリのため `rmdir` で空ディレクトリのみ削除）。

### セキュリティレビュー

`skills/create-html-report`・`skills/setup-firebase-hosting`・`skills/create-pitch-deck`・`skills/create-design-doc`・`skills/setup-github-pages`・`skills/actions-usage-dashboard`・`skills/secure-fill` の修正時は OWASP Top 10・ハードコードされた秘密情報・XSS・コマンドインジェクション・入力バリデーションを必須チェックする。セキュリティ問題がある場合はマージをブロックする。

### 日本語出力

全スキル・Agent・Rule の出力・レポートは日本語で記述する。

## hooks

SessionStart のリマインダー（日本語・委譲・`.claude/` は `_/dotclaude/` 経由・Conventional Commits 厳守・implement-issue は計画承認後）と、`.sh` 編集時の shellcheck（PostToolUse）は `.claude/settings.json` を参照。

## Skill Anatomy

各スキルは `skills/<name>/SKILL.md` に YAML frontmatter + 手順を記述する。`.claude/skills/` からシンボリックリンクで参照される。

```yaml
---
name: <skill-name>
description: <one-line description>
---
```

## Adding a New Skill

1. `create-skill` スキルを呼び出す（scaffold・symlink・update-docs まで自動化）。
   または手動で行う場合:
   1. `skills/<name>/SKILL.md` を作成（frontmatter + 手順）
   2. `.claude/skills/<name>` にシンボリックリンクを作成:
      `ln -s ../../skills/<name> .claude/skills/<name>`
   3. `update-docs` スキルで CLAUDE.md のスキル一覧・構成を更新

## Adding a New Agent

1. `create-agent` スキルを呼び出す（dotclaude-via-temp 準拠で scaffold）。
   または手動で行う場合:
   1. `_/dotclaude/agents/<category>/<name>.md` に frontmatter + 手順を作成
   2. `mv` で `.claude/agents/<category>/<name>.md` に移動
   3. `update-docs` スキルで CLAUDE.md の Sub-agents 一覧を更新
