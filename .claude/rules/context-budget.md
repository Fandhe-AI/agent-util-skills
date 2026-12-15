---
description: context（トークン）を増やさない予算規約。SKILL.md・references・CLAUDE.md・rules・agents のサイズ上限と作業習慣。
applies_to: skills/ と .claude/ と CLAUDE.md を編集する全作業
---

# context 予算規約

スキル起動・新規セッションのたびに SKILL.md・CLAUDE.md・`paths:` 無しの rules が全文 context へ入り、委譲のたびに agent の本文が入る。増やさない。根拠・実測・現状の超過は `../../docs/context-budget.md`。KB は 1,000 バイト（`wc -c`）で数える。

| 対象 | 予算 |
|------|------|
| SKILL.md | 上限 30 KB・目標 20 KB・500 行以下。超えるときは詳細を `references/` へ主題別に分ける |
| references の 1 ファイル | 30 KB 以内。主題別に分け、単一の巨大 `DETAIL.md` に集約しない |
| CLAUDE.md | 20 KB 以下。ツリー・一覧の詳細は `docs/repo-structure-details.md` へ |
| `paths:` 無しの rules | 1 本 5 KB 以下・合計 30 KB 以下。特定パスの作業でしか要らない rule には `paths:` を付ける |
| `.claude/agents/**/*.md` | 1 本 5 KB 目安。frontmatter の `name`・`description`・`model`・`tools` は予算のために変えない |

## 書き方

- SKILL.md は索引と手順の骨格（目的・手順・使い分け・禁止事項）に徹し、仕様の詳細・長い例・判定表は `references/<主題>.md` に置く。SKILL.md から「いつ読むか」を明記して 1 行で指す。
- 経緯・Issue/PR 番号つきの理由・実測記録・長い判定表は、CLAUDE.md・rules・agents に書かず `docs/` へ置く（経緯はコミット・PR 本文）。rules の詳細は `docs/rules/<rule 名>/` へ移して 1 行で指す。規範文と見出しは rule 本体に残す。
- agent は rules の本文を書き写さず、規約名とパスで参照する。分割先を読む場面があるなら、その場面を本文に書く。
- 移設先も節ごとにファイルを分ける（巨大な移設先は元と同じ問題を再生産する）。

## 作業習慣

- 巨大ファイルは全文を読まず、見出しを grep して該当見出しの周辺だけを読む。同じファイルを繰り返し読まない。
- 調査は subagent に委譲し、報告は要点のみ（ログ全文を貼らない）。検証では出力全体と終了コードを確認する（出力はファイルに受ける）。絞るのは呼び出し元への報告だけ。

## 守り方

新しい CI チェックは追加しない。規約と PR レビューで守る。既存の超過は、そのファイルを触る PR で予算内へ寄せる。現状の超過の一覧は `../../docs/context-budget.md`。
