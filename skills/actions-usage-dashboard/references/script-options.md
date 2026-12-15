<!-- source: skills/actions-usage-dashboard/SKILL.md（SKILL.md から逐語で移した詳細） -->
<!-- 最終確認日: 2026-12-16 -->
<!-- 取得状況: ✅ SKILL.md の記述を変更せずに移した（挙動の正は scripts/ と tests/） -->

# スクリプトの引数と制約の詳細

SKILL.md の「使い方」のコマンド例から移した、引数ごとの説明。コマンドの形は SKILL.md の「使い方」が正で、ここは引数の意味・併用の制約を確かめるときに開く。

- fetch_billing の `--usage-csv` は、請求画面の詳細の使用量 CSV（31 日以内）から Dependabot の更新ジョブ（workflow_path が `dynamic/dependabot/`）の分を見分けて含有枠の消費から除く（`dependabot_free`）。Dependabot の PR が起動した通常のワークフローは課金されるので除かない。セルフホストの SKU の行は除き（セルフホスト分は fetch_jobs が担当）、SKU は API と同じ表記にそろえる。billing usage API の代わりに読む経路で、同じ期間の API の rows とは併用しない。CSV を渡した rows をダッシュボードへ初めて載せる更新では `--refresh-template` を付ける（古い雛形は Dependabot の分を区分不明と表示する）。利用者名は rows に入れない。判定規則・列・SKU の写像・制約は data-sources.md「使用量 CSV」節
  - CSV は非公開リポジトリ名・利用者名・金額を含むので、作業ツリーの外（`mktemp -d`）に置く
- fetch_billing の `--assume-current-visibility`、fetch_jobs の重複除去・キャッシュ・`--min-remaining`、summarize の含有分（`--plan`）の扱いは data-sources/ の該当ファイルを参照する（`--assume-current-visibility`・`--plan` は conversion.md、fetch_jobs の重複除去・キャッシュ・`--min-remaining` は jobs-api.md。索引は data-sources.md）
- 大きな org では初回の fetch_jobs が前景の timeout を超える。所要時間の目安と実行の仕方は「大きな org での実行」を参照する
- `--plan` を省くと summarize は `gh api orgs/<org>` を呼ぶ
- build_dashboard.py の `--rows` は、作成では billing が必須（jobs は任意）。`--update` では jobs だけも渡せる。`--template-only` では渡さない。それ以外で省くと何も書かず終了する
- build_dashboard.py の `--refresh-template` は `--update` 専用。ページ（`files/index.html`）をスキル同梱の雛形で置き換える op: set を batch の末尾に足す。2 段目では `--template-if-version <N>`（store 上の `files/index.html` の版）が必須で、無ければ何も書かず終了する。指定しない更新の batch は従来どおり
- build_dashboard.py の `--template-only` は `--update --refresh-template` と併用し、rows・meta を書かずページ（`files/index.html`）だけを版固定の op: set 1 件で置き換える 1 段の経路。`--template-if-version <N>` が必須で、`--rows`・`--asset-url`・`--if-version`・`--add-dataset`・`--title`・`--plan-included-minutes`・`--updated-at`・`--updated-by` とは併用できない（指定すると何も書かず終了）。`--rows` の付け忘れを雛形だけと推測しないため、明示フラグにしている
- build_dashboard.py の各文書は 256 KB 未満、rows は 8 MB 以下。超えると何も書かず非 0 で終了する。`--asset-url` は `/_blob/<id>` 形式のみ受け付ける
- 雛形 `templates/dashboard/index.html` は数値を持たず、集計はページ内の関数が行う。datasets は `billing`（作成時は必須）と `jobs`（任意）の行配列に、それぞれの付帯情報の `billing_meta` / `jobs_meta` が対になる。Dashboard 型の添付ファイルはページへ行の配列しか渡さず、fetch 出力の `since` / `until` / `warnings` / `estimate` / `assume_current_visibility` は届かない。そこで build_dashboard が検証済みの rows 文書から `meta-<source>.json`（`{source, kind, value}` の行。kind は since / until / warning / estimate / estimate_budget_runs / estimate_zero_groups / estimate_zero_runs / assume_current_visibility。値は文字列）を作り、rows と並べてアップロードする。回帰テストは `tests/dashboard-template.test.mjs`
- 1 段目の一覧は「rows → その meta」の順で、2 段目の `--asset-url` もその順・同じ数で渡す（rows 1 つにつき 2 件）。meta の警告文はリポジトリ名を含み得る
