# データ源と換算式: ページへ渡る値

## ページへ渡る値

出典: claude.ai の Dashboard 型 Artifact の `SKILL.md`（An attached file）と `artifact-type/reference/features.md`（A loader）。2026-10-28 に Artifact の read で確かめた。

- 添付する JSON は「行オブジェクトの配列、または `rows` / `data` / `results` の下にある配列」。`dash.data(id).data` には行の配列だけが届き、セルは文字列として扱うのが安全
- `dash.data(id).meta` に値が入るのは、query dataset の `dash.loader` が `meta` を返したときだけで、`kind: "file"` の dataset では使えない
- したがって fetch 出力のトップレベルの `since` / `until` / `warnings` / `estimate` / `assume_current_visibility` / `generated_at` はそのままではページに届かない
- そこで source ごとに付帯情報の dataset を 1 つ対応させる（`billing` ↔ `billing_meta`、`jobs` ↔ `jobs_meta`）。build_dashboard が検証済みの rows 文書から `meta-<source>.json` を作る。行は `{"source": "billing"|"jobs", "kind": "since"|"until"|"warning"|"estimate"|"estimate_budget_runs"|"estimate_zero_groups"|"estimate_zero_runs"|"assume_current_visibility", "value": "<文字列>"}`
  - `since` / `until`: 1 行ずつ（billing は `YYYY-MM`、jobs は `YYYY-MM-DD`。ただし月の途中の分しか無い使用量 CSV の billing は実際に明細がある日付の `YYYY-MM-DD`。月どうし・日どうしの組だけを受理する）
  - `warning`: `warnings` の文字列要素を先頭から最大 20 件。制御文字を除き 300 字で切る
  - `estimate`: 文書の `estimate` がオブジェクトのときだけ 1 行（`value` は `"true"`）
  - `estimate_budget_runs` / `estimate_zero_groups` / `estimate_zero_runs`: jobs 文書の `estimate` に同名キーがあるときだけ 1 行ずつ（`value` は 10 進の整数文字列。bool 以外の 0〜10^9 の整数でなければ build_dashboard は止まる。`method` 等の文字列は渡さない）
  - `assume_current_visibility`: billing 文書の `assume_current_visibility` が `true` のときだけ 1 行（`value` は `"true"`）。偽・欠落なら行を作らない。真偽値以外なら build_dashboard は止まる（`summarize.py` と同じ）
- ページは `withMeta` で行配列と meta 行から `{rows, since, until, warnings, estimate?, assume_current_visibility?}` を組み直し、既存の `span` / `coverage` / `isEstimate` と `quotaApprox` に渡す。meta が読めない（`missing` / `error`、行なし）ときは取得期間が `unknown` になり、注記を出す（読み込み中は出さない）
- source ごとに分けるのは、jobs だけの更新で billing の取得期間が消えないようにするため。meta は rows と同じ版固定・同じ更新の扱いで、meta の警告文も rows と同様にダッシュボードを開ける全員が読める
