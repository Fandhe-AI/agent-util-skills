# CLAUDE.md

This file provides guidance to Claude Code（claude.ai/code）when working with code in this repository.

## Overview

Claude Code・Codex・OpenCode・Hermes Agent・Gemini CLI・Muse Code で使えるユーティリティスキル集。[Fandhe-AI/agent-cli-skills](https://github.com/Fandhe-AI/agent-cli-skills) から `create-html-report`（自己完結 HTML レポート生成）と `setup-firebase-hosting`（Firebase Hosting 公開環境構築）の 2 スキルを移設し、加えて `create-pitch-deck`（企画提案スライド生成）、`create-design-doc`（UI/UX 設計資料生成）、`setup-github-pages`（GitHub Pages ドキュメントサイト構築・更新）、`actions-usage-dashboard`（org の Actions 利用分数を日次集計し Dashboard 型 Artifact で可視化）、`secure-fill`（ログイン情報・カードを暗号化して保管し、値を LLM に見せずに CDP でフォームへ入力）を新規開発して、合わせて 7 スキルを本リポジトリで独立管理する。開発ワークフロースキル（agent-cli-skills）と参照スキル（agent-reference-skills）は vendoring で取り込み、消費専用として扱う。インストールは [vercel-labs/skills](https://github.com/vercel-labs/skills) CLI を使用する。

## Repository Structure

```text
skills/                               -- 本リポジトリが上流ソースとして管理する 7 スキル（各ディレクトリに SKILL.md）
  create-html-report/
    references/                       -- chart 選定・レポート設計・spec schema・a11y/セキュリティ規約
    samples/                          -- report spec の JSON 例（comparison / gantt / time-series）
    scripts/                          -- render_report.py（spec→HTML renderer）、validate_report.py（25 項目検証）
  setup-firebase-hosting/
    scripts/                          -- bootstrap-firebase.sh（GCP/Firebase 環境構築スクリプト）
    tests/                            -- firebase-tools バージョン固定（version-pin.test.mjs）・SA 鍵削除範囲
                                         と 403 全権限検査の回帰テスト（key-deletion-authority.test.mjs /
                                         perm-check-403.test.mjs）
  create-pitch-deck/
    references/                       -- deck-spec.md（deck spec スキーマ）・concept-brief-schema.md（create-design-doc と共有）
    samples/                          -- deck spec の JSON 例（screens/ に埋め込み用サンプル画像を含む）
    scripts/                          -- build_slides.py（spec→自己完結 HTML renderer）、validate_slides.py（Playwright によるはみ出し・自己完結性・inline JS 安全性・必須スライド検証、全スライド PNG 撮影）
  create-design-doc/
    references/                       -- design-doc-structure.md・wireframe-guidelines.md・concept-brief-schema.md（create-pitch-deck と共有）
    templates/                        -- flow-diagram-template.html・wireframe-template.html・storyboard-template.html
    scripts/                          -- capture_screenshot.py（Playwright PNG 撮影）、check_overflow.py（レイアウト崩れ検証）
  actions-usage-dashboard/
    references/                       -- data-sources.md（API 項目と出力列の対応・有料分と含有枠の換算式・セルフホスト判定・権限・レート制限・終了コード）
    templates/                        -- dashboard/index.html（数値を持たない Dashboard 型ページ雛形。集計・グルーピング切替はページ内で行う）
    scripts/                          -- _common.py（fetch_billing / fetch_jobs / summarize 共通の gh_api・atomic_write_json・FetchError・nonneg_num・safe・CTRL_RE・MAX_NAME_LEN・ORG_RE・MONTH_RE・DAY_RE・ISO_RE・MAX_ROWS_BYTES・parse_concatenated_json。build_dashboard は _common を import せず ORG_RE・ISO_RE・MAX_ROWS_BYTES・atomic_write_json・safe・CTRL_RE を複製し、正典は _common、複製はテストで一致検査）、fetch_billing.py（billing usage API または請求画面の使用量 CSV（--usage-csv。Dependabot 分を dependabot_free に分ける）→ GitHub ホストランナーの日次行）、fetch_jobs.py（jobs API → セルフホストの日次行・増分キャッシュ・抜き取り推定モード）、summarize.py（ターミナル向け 20 行以内の要約・セルフホスト移行候補）、build_dashboard.py（Artifact 書き込み用 JSON・batch の一括生成）
    tests/                            -- test_fetch_billing.py・test_fetch_jobs.py・test_summarize.py・test_build_dashboard.py（回帰テスト）、dashboard-template.test.mjs（node:test による雛形検証。Python テストは CI の skill-tests ジョブで直接実行）、fixtures/dashboard/（合成データ）
  setup-github-pages/
    references/                       -- site-format.md（nav.toml スキーマ・予約アセット名・Markdown 対応範囲）、scaffold-reference.md（scaffold 分類・競合・利用者区間）、maintenance.md（FF_REV 更新・上流改修追跡）、update-recovery.md（更新失敗時の復旧手順）
    templates/                        -- FF_REV・pages.yml・nav.toml・index.md・rust-toolchain.toml 雛形
    scripts/                          -- build-local.sh（固定 rev の匿名 cargo install → 生成 → 帰属表記の存在確認）、check_repo.sh（owner/repo 検証）、update-snapshot.sh（更新の記録・復旧）、check_site.py（検証）、scaffold.py（モード判定・配置・更新・競合差分）、_common.py（検証・無害化）
    tests/                            -- rev-pin.test.mjs（FF_REV 固定・テンプレート整合検証）、test_rebrand.py（check_site・scaffold・verify_attribution・update-snapshot の回帰テスト。名前は旧構成の名残）、fixtures/
  secure-fill/
    references/                       -- threat-model.md（守れること・守れないこと・運用の注意）
    scripts/                          -- secure_fill.py（add / list / rm / fill。SQLite + AES-GCM・鍵は keychain / Secret Service / passphrase・CDP で origin 確認後に検証済みの欄へ値を設定）、requirements.txt（cryptography・websockets）
    tests/                            -- test_secure_fill.py（origin 正規化・カード番号・有効期限・TOTP・ラベル・CDP 宛先の回帰テスト。標準ライブラリのみ）
.agents/skills/                       -- vendored スキル（消費専用。npx skills update で同期・直接編集しない）
  comment-code/ contribute-skill/ create-commit/ create-issue/ create-issue-tree/ create-plan/ create-pr/
  implement-issue/ implement-issue-tree/ implement-review/ implement-review-pr/ init-claude/
  project-add-items/ project-archive-done/ project-create-issues/ project-init/
  project-sync-issues/ project-update-items/ project-view-status/ setup-repo-guards/ sync-skills-lock/
  update-claude/ update-docs/ update-issue-tree/     -- Fandhe-AI/agent-cli-skills から日次同期（24件）
  anthropic-claude-code/ anthropic-claude-code-extend/ github-docs/
  openai-codex/ hermes-agent/ google-gemini-cli/ meta-muse-code/
                                       -- Fandhe-AI/agent-reference-skills から日次同期（7件）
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
  workflows/
    ci.yml                            -- スキル構造検証・6 ツール中立の静的検査（structure）+ skill-tests（node:test と Python unittest。PR の変更が .agents/・.claude/・skills-lock.json・CLAUDE.md・AGENTS.md だけなら changed-paths で step を skip、main への push は常に全体実行）+ lint-docs
    ai-review.yml                     -- ai-review（provider: codex）による PR レビュー（Fandhe-AI/actions を @latest で呼び出す wrapper）
    update-external.yml               -- vendored スキルの日次同期（Fandhe-AI/actions の update-external.yml wrapper）
    main-red-notify.yml               -- main の CI が赤で終わったら Issue で知らせる（workflow_run。Fandhe-AI/actions の main-red-issue を @latest で呼び出す）
  scripts/
    check-skill-structure.sh          -- SKILL.md frontmatter（name/description/user-invocable）・skills-lock.json 検証
    check-tool-neutral.sh             -- 6 ツール中立の静的検査（検出語・sandbox 節・cwd 相対の同梱スクリプトパス。--strict で違反があれば exit 1）
    test_check_tool_neutral.py        -- check-tool-neutral.sh の回帰テスト（標準ライブラリの unittest・SKILL_DIR 正規形のフェンスも実行）
  tool-neutral-exclude.txt            -- 静的検査から外すスキル名（既定は空）
docs/
  README.md                           -- docs/ の索引
  skill-network-requirements.md       -- 各スキルのネットワーク・sandbox 実行要件
AGENTS.md                             -- ai-review が参照するレビュー観点集
```

## 委譲方針（必読）

main の役割は **対話・計画・委譲・報告** に徹する。token を消費する作業（調査・ファイル作成・編集・レビュー）は専門サブエージェントへ委譲する。

### パスベースの目安

| 操作対象パス | モード | 適用ルール |
|------------|--------|-----------|
| `docs/`・`.claude/` の**閲覧のみ** | 調査・設計モード | `.claude/rules/delegation.md` |
| `skills/`・`.claude/agents/`・`.claude/rules/`・`CLAUDE.md` の**作成・編集** | 作成・編集モード | `.claude/rules/delegation-impl.md` |

`.agents/skills/` は vendored な消費専用ディレクトリのため、このマッピングの対象外（直接編集しない）。

### model 配分戦略

| 用途 | model |
|------|-------|
| 判定・生成（スキル著作・レビュー・調査） | Sonnet |
| 機械的・集計処理（frontmatter lint・ドキュメント更新） | Haiku |
| 複雑な計画立案 | Opus |

### 並列化

独立タスクは**同一メッセージ内で複数 Agent を起動**して並列実行する。依存関係がある場合のみ逐次実行。

例: 「skill-explorer で横断調査」と「reference-researcher で外部仕様確認」は並列起動可。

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
| `ruleset-policy.md` | setup-repo-guards / implement-issue-tree / ruleset を変更する全作業 | ブランチ ruleset 方針（`strict_required_status_checks_policy` は必ず false・required check の `integration_id` 束縛・条件付きチェックを required にしない・一括更新後の 3 軸 + classic BP 検証） |
| `tool-neutral-skills.md` | skill-author / skill-reviewer / `skills/` を編集する全作業 | 6 ツール（Claude Code / Codex / OpenCode / Hermes Agent / Gemini CLI / Muse Code）中立の書き方（委譲・確認と承認・引数・sandbox 節・同梱スクリプトは読み込んだ SKILL.md の場所〔`SKILL_DIR`〕から実行）。`.github/scripts/check-tool-neutral.sh --strict` による静的検査 |
| `github-actions.md` | `.github/workflows/` を変更する作業 / `skills/` の lockfile を変更する作業 | GitHub Actions のキャッシュ方針（容量上限と課金の前提・効果測定・保存は main への push だけ・ルートの lockfile だけをハッシュ・PR チェックリスト・配布物の lockfile が利用側のキャッシュキーに与える影響） |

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

## hooks（settings.json）

`.claude/settings.json` に SessionStart hook を設定する。セッション開始時に以下のリマインダーを echo で出力する。

- 日本語でやりとりする
- 作業は subagent へ委譲し main の token 消費を抑える（delegation.md / delegation-impl.md）
- `.claude/` 配下の編集は `_/dotclaude/` 経由（dotclaude-via-temp）
- Conventional Commits 厳守（`--no-verify` 禁止）

`.claude/settings.json` には PostToolUse hook（matcher: `Edit|Write`）も設定する。`.sh` ファイルの編集時のみ `shellcheck` を実行し、結果を出力する（非ブロッキング。shellcheck 未導入時は何もしない）。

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
