# Repository Structure 詳細

`CLAUDE.md` の `## Repository Structure` は各行を 1〜2 行の要約に留める。この文書は `skills/` 配下の各スキルと `.github/` について、スクリプト・テスト・vendored 一覧の説明を省略せずに残した原本である。ディレクトリを足す・変えるときは、`CLAUDE.md` のツリーに要約を、この文書に詳細を書く。

## skills/ と vendored スキルの詳細ツリー

```text
skills/                               -- 本リポジトリが上流ソースとして管理する 7 スキル（各ディレクトリに SKILL.md）
  create-html-report/
    references/                       -- chart 選定・レポート設計・spec schema・a11y/セキュリティ規約
    samples/                          -- report spec の JSON 例（comparison / gantt / time-series）
    scripts/                          -- render_report.py（spec→HTML renderer）、validate_report.py（25 項目検証）
  setup-firebase-hosting/
    references/                       -- 詳細（bootstrap-script.md・site-config.md・deploy-workflow.md・troubleshooting.md・decision-background.md・version-pin.md。SKILL.md の「参照索引」が読む条件を示す）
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
    references/                       -- data-sources.md（API 項目と出力列の対応・有料分と含有枠の換算式・セルフホスト判定・権限・レート制限・終了コード）、script-options.md（スクリプトの引数と制約）、large-org-run.md（大きな org での fetch_jobs 実行）、update-flow.md（更新・移行・雛形差し替えの手順）、check-document.md（ページ書き込み後の check 文書の確認）、troubleshooting.md（よくある失敗の表）
    templates/                        -- dashboard/index.html（数値を持たない Dashboard 型ページ雛形。集計・グルーピング切替はページ内で行う）
    scripts/                          -- _common.py（fetch_billing / fetch_jobs / summarize 共通の gh_api・atomic_write_json・FetchError・nonneg_num・safe・CTRL_RE・MAX_NAME_LEN・ORG_RE・MONTH_RE・DAY_RE・ISO_RE・MAX_ROWS_BYTES・parse_concatenated_json。build_dashboard は _common を import せず ORG_RE・ISO_RE・MAX_ROWS_BYTES・atomic_write_json・safe・CTRL_RE を複製し、正典は _common、複製はテストで一致検査）、fetch_billing.py（billing usage API または請求画面の使用量 CSV（--usage-csv。Dependabot 分を dependabot_free に分ける）→ GitHub ホストランナーの日次行）、fetch_jobs.py（jobs API → セルフホストの日次行・増分キャッシュ・抜き取り推定モード）、summarize.py（ターミナル向け 20 行以内の要約・セルフホスト移行候補）、build_dashboard.py（Artifact 書き込み用 JSON・batch の一括生成）
    tests/                            -- test_fetch_billing.py・test_fetch_jobs.py・test_summarize.py・test_build_dashboard.py（回帰テスト）、dashboard-template.test.mjs（node:test による雛形検証。Python テストは CI の skill-tests ジョブで直接実行）、fixtures/dashboard/（合成データ）
  setup-github-pages/
    references/                       -- site-format.md（nav.toml スキーマ・予約アセット名・Markdown 対応範囲）、scaffold-reference.md（scaffold 分類・競合・利用者区間）、maintenance.md（FF_REV 更新・上流改修追跡）、update-recovery.md（更新失敗時の復旧手順）、update-steps.md（更新の U0・U1・U5 のコマンドと U2・U3 の本文）、new-setup-steps.md（新規構築の確認項目・N1・N4 のコマンド）、verification.md（検証の項目）、update-flow.md（更新フローの終了コード別対処・報告項目）、local-build.md（仕組み・ブラウザ確認・THIRD-PARTY-LICENSES）、operation-notes.md（運用上の注意）、troubleshooting.md（よくある失敗）
    templates/                        -- FF_REV・pages.yml・nav.toml・index.md・rust-toolchain.toml 雛形
    scripts/                          -- build-local.sh（固定 rev の匿名 cargo install → 生成 → 帰属表記の存在確認）、check_repo.sh（owner/repo 検証）、update-snapshot.sh（更新の記録・復旧）、check_site.py（検証）、scaffold.py（モード判定・配置・更新・競合差分）、_common.py（検証・無害化）
    tests/                            -- rev-pin.test.mjs（FF_REV 固定・テンプレート整合検証）、test_rebrand.py（check_site・scaffold・verify_attribution・update-snapshot の回帰テスト。名前は旧構成の名残）、fixtures/
  secure-fill/
    references/                       -- threat-model.md（守れること・守れないこと・運用の注意）
    scripts/                          -- secure_fill.py（add / list / rm / fill。SQLite + AES-GCM・鍵は keychain / Secret Service / passphrase・CDP で origin 確認後に検証済みの欄へ値を設定）、requirements.txt（cryptography・websockets）
    tests/                            -- test_secure_fill.py（origin 正規化・カード番号・有効期限・TOTP・ラベル・CDP 宛先の回帰テスト。標準ライブラリのみ）
.agents/skills/                       -- vendored スキル（消費専用。npx skills update で同期・直接編集しない）
  comment-code/ contribute-skill/ create-commit/ create-issue/ create-issue-tree/ create-plan/ create-pr/ decide-before-ask/ dev-principles/
  implement-issue/ implement-issue-tree/ implement-review/ implement-review-pr/ init-claude/ manage-worktrees/
  project-add-items/ project-archive-done/ project-create-issues/ project-init/
  project-sync-issues/ project-update-items/ project-view-status/ setup-repo-guards/ sync-skills-lock/
  update-claude/ update-docs/ update-issue-tree/     -- Fandhe-AI/agent-cli-skills から日次同期（27件）
  anthropic-claude-code/ anthropic-claude-code-extend/ github-docs/
  openai-codex/ hermes-agent/ google-gemini-cli/ meta-muse-code/
                                       -- Fandhe-AI/agent-reference-skills から日次同期（7件）
skills-lock.json                      -- vendored スキルの source・skillPath・computedHash 台帳
```

## .github/ の詳細ツリー

```text
.github/
  workflows/
    ci.yml                            -- スキル構造検証・6 ツール中立の静的検査（structure）+ skill-tests（node:test と Python unittest。PR の変更が .agents/・.claude/・skills-lock.json・CLAUDE.md・AGENTS.md だけなら changed-paths で step を skip、main への push は常に全体実行）+ lint-docs
    ai-review.yml                     -- ai-review（provider: codex）による PR レビュー（Fandhe-AI/actions を @latest で呼び出す wrapper）
    update-external.yml               -- vendored スキルの日次同期（Fandhe-AI/actions の update-external.yml wrapper）
    main-red-notify.yml               -- main の CI が赤で終わったら Issue で知らせる（workflow_run。Fandhe-AI/actions の main-red-issue を @latest で呼び出す）
  scripts/
    check-skill-structure.sh          -- SKILL.md frontmatter（name/description/user-invocable）・skills-lock.json 検証
    check-tool-neutral.sh             -- 6 ツール中立の静的検査（検出語・sandbox 節・cwd 相対の同梱スクリプトパス。--strict で違反があれば exit 1）
    check_skill_description.py        -- description の上限と frontmatter の検査（設定は同じ場所の skill-description-config.json。5 リポジトリ共通版）
    test_check_skill_description.py   -- 上の自己テスト
    test_check_tool_neutral.py        -- check-tool-neutral.sh の回帰テスト（標準ライブラリの unittest・SKILL_DIR 正規形のフェンスも実行）
    test_check_skill_structure.py     -- check-skill-structure.sh の回帰テスト（大きな frontmatter でキーを誤って無いと判定しないこと）
  tool-neutral-exclude.txt            -- 静的検査から外すスキル名（既定は空）
```

## Rules 表の概要列（全文）

`CLAUDE.md` の Rules 表では次の 3 行の「概要」を短くしてある。全文は次のとおり。

| ファイル | 対象 | 概要 |
|---------|------|------|
| `ruleset-policy.md` | setup-repo-guards / implement-issue-tree / ruleset を変更する全作業 | ブランチ ruleset 方針（`strict_required_status_checks_policy` は必ず false・required check の `integration_id` 束縛・条件付きチェックを required にしない・一括更新後の 3 軸 + classic BP 検証） |
| `tool-neutral-skills.md` | skill-author / skill-reviewer / `skills/` を編集する全作業 | 6 ツール（Claude Code / Codex / OpenCode / Hermes Agent / Gemini CLI / Muse Code）中立の書き方（委譲・確認と承認・引数・sandbox 節・同梱スクリプトは読み込んだ SKILL.md の場所〔`SKILL_DIR`〕から実行）。`.github/scripts/check-tool-neutral.sh --strict` による静的検査 |
| `github-actions.md` | `.github/workflows/` を変更する作業 / `skills/` の lockfile を変更する作業 | GitHub Actions のキャッシュ方針（容量上限と課金の前提・効果測定・保存は main への push だけ・ルートの lockfile だけをハッシュ・PR チェックリスト・配布物の lockfile が利用側のキャッシュキーに与える影響） |

## スキル・エージェントを手動で足す手順（全文）

`CLAUDE.md` から原文のまま移した。

### Adding a New Skill

1. `create-skill` スキルを呼び出す（scaffold・symlink・update-docs まで自動化）。
   または手動で行う場合:
   1. `skills/<name>/SKILL.md` を作成（frontmatter + 手順）
   2. `.claude/skills/<name>` にシンボリックリンクを作成:
      `ln -s ../../skills/<name> .claude/skills/<name>`
   3. `update-docs` スキルで CLAUDE.md のスキル一覧・構成を更新

### Adding a New Agent

1. `create-agent` スキルを呼び出す（dotclaude-via-temp 準拠で scaffold）。
   または手動で行う場合:
   1. `_/dotclaude/agents/<category>/<name>.md` に frontmatter + 手順を作成
   2. `mv` で `.claude/agents/<category>/<name>.md` に移動
   3. `update-docs` スキルで CLAUDE.md の Sub-agents 一覧を更新
