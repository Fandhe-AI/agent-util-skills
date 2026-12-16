# context 予算の根拠と現状

`.claude/rules/context-budget.md`（常時ロードされる要点）の詳細。守る手段は規約と PR レビューで、CI チェックは足さない。KB は 1,000 バイト（`wc -c`）で数える。

## なぜ予算が要るか

スキルを起動すると SKILL.md が、セッションを始めると CLAUDE.md・`paths:` の無い rules が全文 context へ入る。委譲のたびに agent の本文も入る。読まれる量は書いた量に比例し、手順に不要な経緯・実測記録・判定表は毎回の token になる。

## 予算の一覧

| 対象 | 予算 | 2026-12-16 の実測 |
|------|------|------------------|
| SKILL.md（`skills/` の自前 7 本） | 上限 30 KB・目標 20 KB・500 行以下 | 30 KB 超 0 本（最大 `setup-github-pages` 29,856 B）・20 KB 超 6 本・500 行超 0 本（最大 415 行） |
| references の 1 ファイル | 30 KB 以内・主題別 | 34 本中 30 KB 超 1 本（`actions-usage-dashboard/references/data-sources.md` 88,159 B） |
| CLAUDE.md | 20 KB 以下 | 導入前 19,513 B → 導入後 19,959 B |
| `paths:` 無しの rules | 1 本 5 KB 以下・合計 30 KB 以下 | 点検前は 9 本・54,005 B（`ruleset-policy.md` 22,537 B・`security.md` 9,683 B が 5 KB 超）。点検後は本規約を含む 9 本・29,786 B で、最大は `security.md` の 4,992 B。原則の節の追加（+1,193 B）で 30 KB を超えるため、著作時にしか要らない `description-style.md`（4,864 B）に `paths:` を付け、8 本・26,115 B にした |
| `.claude/agents/**/*.md`（12 本） | 1 本 5 KB 目安 | 点検前は 80,139 B で 11 本が 5 KB 超（最大 10,260 B）。点検後は 56,994 B で、5 KB 超は 5 本（`skill-reviewer.md` 7,950 B・`test-runner.md` 7,604 B・`security-auditor.md` 5,333 B・`reference-researcher.md` 5,143 B・`agent-author.md` 5,073 B）。圧縮で意味が変わらないよう、禁止・許可・責務・判定基準・終了条件は元のまま残した |

`.claude/skills/` の実ディレクトリの管理スキル（`create-skill` 8,835 B・`create-agent` 8,095 B）は予算内。symlink と `.agents/skills/*`（配布されたコピー）はこのリポジトリで編集しないため対象外で、一覧にも含めない。

## 何をどこへ書くか

| 内容 | 置き場所 |
|------|----------|
| 手順の骨格・使い分け・禁止事項 | SKILL.md |
| 仕様の詳細・長い例・判定表 | `skills/<name>/references/<主題>.md` |
| 規約の詳細・長い例・実測記録 | `docs/`（rules の詳細は `docs/rules/<rule 名>/`） |
| 経緯・Issue/PR 番号つきの理由 | コミット・PR 本文 |

## 現状の超過（このリポジトリで未解消）

この規約の導入 PR では `skills/**` に触れていない。次は別途、そのスキルを触る PR で予算内へ寄せる。

| ファイル | サイズ | 備考 |
|----------|--------|------|
| `skills/actions-usage-dashboard/references/data-sources.md` | 88,159 B | 30 KB 超。主題別に分ける |
| `skills/setup-github-pages/SKILL.md` | 29,856 B | 上限内だが目標 20 KB 超（目標超は他に 5 本） |
| `.claude/rules/tool-neutral-skills.md` | 32,271 B | `paths:` 付きのため常時ロードではないが、`skills/`・`.claude/agents/` を触ると全文入る |
| `.claude/rules/skill-authoring.md`・`.claude/rules/github-actions.md` | 12,653 B・11,506 B | 同上（`paths:` 付き） |
| `.claude/agents/quality/skill-reviewer.md`・`test-runner.md`・`security-auditor.md`・`reference-researcher.md`・`agent-author.md` | 6,278 B・7,604 B・5,266 B・5,143 B・5,136 B（`agent-author.md`） | 意味の保存を優先して 5 KB 目安を超えている。skill-reviewer と security-auditor は報告書式を `docs/agents/<name>/report-format.md` へ原文のまま移した（観点 A〜G の判定基準は本文に残した）。許可コマンドの列挙・報告書式（test-runner）などは元のまま残した |

`paths:` 付きの rules は予算の対象（5 KB・合計 30 KB）外だが、該当パスの作業では全文入るため、大きいものは詳細を `docs/rules/<rule 名>/` へ移す候補になる。

## 作業時の習慣

- 巨大ファイルは全文を読まず、見出しを grep して該当見出しの周辺だけを読む。
- 同じファイルを繰り返し読まない。必要な箇所は 1 回で読み切り、要点を計画に写す。
- 調査は subagent に委譲し、要約だけ受け取る。報告にログ全文を貼らない。
- 大きい出力（`gh`・`git log`・テストログなど）は、`mktemp` で作ったリポジトリの外の一時ファイルに受ける。終了コード・件数・失敗と警告の箇所は必ず確認する。使い終えたら、自分が作ったファイルだけを `rm` で消す（`rm -rf` は使わない）。絞るのは呼び出し元への報告だけで、検証では出力全体を確かめる。
- 移設先を作るときは節ごとにファイルを分ける。

## 測り方

```bash
# SKILL.md
wc -c skills/*/SKILL.md | sort -rn | head
# references の 30 KB 超
git ls-files 'skills/*/references/**' | tr '\n' '\0' | xargs -0 wc -c | grep -v ' total$' | awk '$1>30000'
# CLAUDE.md・rules・agents
wc -c CLAUDE.md .claude/rules/*.md .claude/agents/*/*.md
```
