# データ源と換算式: 概要・日付と期間の規約

## 概要

| データ源 | 担当スクリプト | 対象 |
|---|---|---|
| billing usage API | [`fetch_billing.py`](../../scripts/fetch_billing.py) | GitHub ホストランナー |
| 使用量 CSV（請求画面の詳細レポート） | [`fetch_billing.py --usage-csv`](../../scripts/fetch_billing.py) | GitHub ホストランナー（billing usage API の代わり。Dependabot を見分けられる） |
| Actions runs / jobs API | [`fetch_jobs.py`](../../scripts/fetch_jobs.py) | セルフホストランナー |

2 つの対象は互いに重ならない。billing usage API はセルフホストの明細を返さず（`fetch_billing.py` の API 経路は SKU による除外をしていない。API が返さないことに依存している）、jobs 側は GitHub ホストの job を行にしない。使用量 CSV にはセルフホストの SKU の行があるため、`--usage-csv` 経路だけが読み込み時に除く（「使用量 CSV」節。[billing.md](billing.md)）。

料金区分 `charge_class` は次の 6 値である。

| 値 | 意味 | 出力元 |
|---|---|---|
| `paid` | 金額が発生した分 | billing |
| `included` | 含有枠で賄われた分（非公開・internal リポジトリ） | billing |
| `public_free` | 公開リポジトリの無料分 | billing |
| `dependabot_free` | Dependabot の更新ジョブ（workflow_path が `dynamic/dependabot/`）の非有料分。含有枠を消費しない（公開範囲に依らない）。Dependabot の PR が起動した通常のワークフローは含まない | billing（`--usage-csv` だけ） |
| `unknown` | 利用日時点の公開範囲を確認できない非有料分（既定の非有料分） | billing |
| `self_hosted` | セルフホストランナー。GitHub への支払いなし | jobs |

## 日付と期間の規約

- 日付はすべて UTC で扱う（公式: 利用は UTC で記録される。出典は末尾の「出典」節。[permissions-sources.md](permissions-sources.md)）
- billing の `day` は明細の `date` を UTC に直した日。対象月でない明細は捨てる
- jobs の `day` は job の `started_at` の UTC 日
- 期間の指定は billing が `--since` / `--until`（`YYYY-MM`、`--until` の上限は UTC の当月）、jobs が `--since`（`YYYY-MM-DD`）
- 出力の `since` / `until` は取得済みの範囲を表し、消費側（summarize.py・ダッシュボード）は範囲外を 0 でなく未取得と読む。billing は API 経路と、指定期間の全日に明細がある使用量 CSV では月（`YYYY-MM`）。月の途中の分しか無い CSV（例: 7/15〜31 だけ）は、指定月ではなく実際に明細がある日付（`YYYY-MM-DD`、指定期間の外の日は含めない）で出す。月で出すと未取得の分が「取得済み・利用ゼロ」と読まれ、月初の欠損なしとして残量・消費割合が確定値になるため。実際の範囲が指定期間の一部だけのときは `warnings` にも出る。明細が無い日が月初・月末に続くだけの CSV も同じ扱いになり、その場合は月初・月末が欠ける旨の警告が出る（利用ゼロの日と未取得は CSV だけでは区別できない）
- billing の期間は最大 24 か月（since から until まで）。超えると gh を呼ばずに終了コード 1 で終わる。24 は同系エンドポイント（ai_credit / premium_request / usage/summary）の公式記載「過去 24 か月のみ」に合わせた値である。usage 本体のページ（rest/billing/usage）には保持期間の記載が無く、**未確認**（確認日 2026-10-24）。billing-reports の「集計レポートは最大 1 年・詳細レポートは最大 31 日」は Web UI のレポート期間で、API の保持期間ではない
- summarize.py の rows 入力は 8 MB 以下（build_dashboard.py と同じ。超えると終了コード 1）。グラフは 744 日（24 か月 x 31 日）を超えると描画せず警告を出す
