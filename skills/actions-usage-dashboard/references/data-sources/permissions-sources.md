<!-- source: skills/actions-usage-dashboard/scripts（fetch_billing.py / fetch_jobs.py の実装）と .agents/skills/github-docs/references/rest-api/（billing/usage.md・overview/rate-limits.md・overview/permissions.md）。公式: https://docs.github.com/en/rest/billing/usage 、https://docs.github.com/en/rest/authentication/permissions-required-for-fine-grained-personal-access-tokens 、https://docs.github.com/en/billing/reference/billing-reports 、https://docs.github.com/en/billing/reference/product-and-sku-names 、https://docs.github.com/en/billing/reference/actions-runner-pricing 、https://docs.github.com/en/billing/concepts/product-billing/github-actions 、https://docs.github.com/en/actions/how-tos/manage-workflow-runs/re-run-workflows-and-jobs 、https://docs.github.com/en/rest/orgs/orgs -->
<!-- 最終確認日: 2026-10-28 -->
<!-- 取得状況: ✅ 実装と公式文書（docs.github.com）で確認済み: fine-grained token の権限名（実機は未検証。動作確認済みの経路は classic token の admin:org のみで、org 設定の書き込みを含む広いスコープ。使い終えたら失効させる）・run の再実行期間（初回実行から 30 日）・orgs/<org> でプランを含む全詳細を見る条件（owner。classic は admin:org、GitHub App は Organization plan 権限） / ⚠️ 未確認: billing usage の保持期間（本体ページに記載なし）、orgs/<org> の fine-grained PAT 用の権限、Actions の分数について請求画面と API の更新間隔・時差の公式記載（docs.github.com に見つからなかった）、billing manager が billing usage API を呼べるか、含有枠の消費の換算（定価 ÷ Linux 単価）の公式な明記（docs.github.com は倍率を明記せず SKU ごとの分単価だけを載せる。github.blog の FAQ と #221 の実測は定価換算を支持する）、arm64・slim・GPU の SKU が含有分を消費するか、使用量 CSV のセルフホスト SKU の名前の一覧（公式の SKU 一覧に無い。実 CSV で `actions_self_hosted_linux` を観測しただけ）、larger runner など写像表に無い SKU の API 表記、larger runner の jobs API の `runner_name` が `GitHub Actions <id>` の形か（セルフホスト判定の除外条件の前提。標準ランナーだけ実データで確認済み）、`actions_macos` と API の `Actions macOS 3-core` の単価の一致（実データでの照合は未実施） / 実 org の使用量 CSV での確認済み: 公式のフィールド表の列名で読み込めること、SKU 表記が API と違うこと、セルフホストの SKU 行があること、username が `dependabot[bot]` の行の多くが通常のワークフローであること（#228 の後続）、Dependabot の更新ジョブを dependabot_free に分けて含有枠から除けること（2026-10-28。#232 の後）、請求画面が削除済みリポジトリの区分不明分を含有枠に数えること（2026-10-28。#221） -->

# データ源と換算式: 権限・出典・確認状況

## 必要な権限

トークンはスクリプトが扱わず、`gh` の認証だけに頼る。付与は billing 閲覧に必要な範囲に限る。

| 用途 | 必要な権限 |
|---|---|
| billing usage（`organizations/<org>/settings/billing/usage`） | 公式は org の administrator を要求する（出典: rest/billing/usage）。billing manager で呼べるかは**未確認**。公式文書の記述は食い違う。rest/billing/usage の本体ページと permissions-required ページは、fine-grained token（GitHub App の user / installation access token・fine-grained PAT）で "Administration" の Organization permissions（read）があれば呼べるとする（確認日 2026-10-24）。一方、使用状況レポートのチュートリアルは課金エンドポイントが fine-grained token に対応しないとする（この確認日にチュートリアルの URL は特定できず再確認していない）。実機で確かめていないため fine-grained token は使わない。動作確認済みの経路は classic token の `admin:org` だけで、org 設定の書き込みを含む広いスコープである。公式文書で classic のより狭いスコープを確認できるまで、これ以外は推奨しない。使い終わったらトークンを失効させるか、有効期限の短いトークンを使う |
| jobs（runs / jobs / リポジトリ一覧） | リポジトリ一覧 `orgs/<org>/repos` は Repository permissions の "Metadata"（read）、`actions/runs` と `runs/<id>/jobs` は Repository permissions の "Actions"（read）（出典: permissions-required ページ）。`fetch_billing.py` も visibility の取得に `orgs/<org>/repos` を呼ぶため、"Metadata"（read）が要る。実機は未検証 |
| プラン名（`orgs/<org>`。summarize.py が含有分の引き当てに呼ぶ。`--plan` を指定すれば呼ばない） | 公式: 全詳細を見るには org の owner であること。classic PAT / OAuth app token は `admin:org` scope、GitHub App は Organization plan 権限が要る（出典: rest/orgs/orgs）。`plan` が全詳細に含まれるとは明記されていない。fine-grained PAT 用の権限は permissions-required ページに `GET /orgs/{org}` が載っておらず、**未確認**（権限名は創作しない）。取得に失敗（権限不足を含む）すると警告を出し、含有分は「不明」のまま続行する（summarize.py の実装）。最小権限にしたいときは `--plan` で明示する |
| `rate_limit` | 権限不要 |

## 出典

確認日は 2026-10-24（Actions 課金ページの含有分・larger runner の記述のみ 2026-10-28）。

- https://docs.github.com/en/rest/authentication/permissions-required-for-fine-grained-personal-access-tokens : `orgs/<org>/repos` は Repository "Metadata"（read）、runs / jobs は Repository "Actions"（read）。`organizations/<org>/settings/billing/usage` は Organization "Administration"（read）。`GET /orgs/{org}` は載っていない
- https://docs.github.com/en/rest/billing/usage : 呼び出せるのは organization の administrator。billing manager の記載は無い。fine-grained token は "Administration" organization（read）で対応と記載。「過去 24 か月のみ」の注記は ai_credit / premium_request / usage/summary にあり、`/settings/billing/usage` 本体には保持期間の記載が無い（未確認）
- https://docs.github.com/en/actions/how-tos/manage-workflow-runs/re-run-workflows-and-jobs : workflow run・失敗した job・個別の job は初回実行から 30 日まで再実行できる（同梱 docs の `actions/limits.md` に再実行 50 回の上限もある）
- https://docs.github.com/en/rest/orgs/orgs : `GET /orgs/{org}` の全詳細は org owner のみ。OAuth app token と classic PAT は `admin:org`、GitHub App は Organization plan 権限
- 使用状況レポートのチュートリアル（公式。URL は特定できておらず 2026-10-24 は未再確認）: 課金系エンドポイントは fine-grained token 非対応とする記述（上の rest/billing/usage と食い違う）
- https://docs.github.com/en/billing/reference/billing-reports : 利用はすべて UTC で記録される。集計レポートは最大 1 年・詳細レポートは最大 31 日（Web UI のレポート期間で、API の保持期間ではない）。詳細レポートは Web UI 専用で、REST API は集計済みの情報だけを返す
- https://docs.github.com/en/billing/concepts/product-billing/github-actions : 含有分の消費の倍率は記載なし（SKU ごとの分単価のみ）。larger runner は常に課金される。arm64 が含有分を消費するかは記載なし。artifact storage の使用量は 6〜12 時間以内に更新される（minutes の記載ではない）
- 未確認: Actions の分数について請求画面と API の更新間隔・時差（https://docs.github.com/en/billing/how-tos/products/view-productlicense-use を含め、上記のどのページにも記載が無い）

## 関連

- [SKILL.md](../../SKILL.md)
- [`fetch_billing.py`](../../scripts/fetch_billing.py)
- [`fetch_jobs.py`](../../scripts/fetch_jobs.py)
