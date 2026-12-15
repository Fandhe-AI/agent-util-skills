<!-- source: skills/actions-usage-dashboard/SKILL.md（SKILL.md から逐語で移した詳細） -->
<!-- 最終確認日: 2026-12-16 -->
<!-- 取得状況: ✅ SKILL.md の記述を変更せずに移した（挙動の正は scripts/ と tests/） -->

# よくある失敗と回避策

SKILL.md の「よくある失敗」から移した表。エラーや想定外の挙動に当たったときに開く。

| 問題 | 回避策 |
|------|--------|
| 原因を探して rows JSON や index.html を開く | 終了コードとエラー行だけで判断する |
| Artifact のタイトルと `--title` がずれて更新時に見つからない | 作成時に同じ文字列を指定する |
| `--asset-url` の順序・数が一覧とずれる（meta を忘れて rows の数だけ渡す） | 1 段目が出した一覧（rows → meta の交互）の順で控え、同じ順・同じ数で渡す |
| 更新の batch が `billing_meta` / `jobs_meta` の版不一致で拒否される | `ArtifactData list` で meta の版も取り直す。store に meta が無い既存ダッシュボードは「既存ダッシュボードの移行」で `--add-dataset` する |
| ページに「取得期間（since / until）が読めず」の注記が出る | meta が無い古いダッシュボード。「既存ダッシュボードの移行」を行う |
| 雛形を直しても既存ダッシュボードの表示が変わらない | 更新フローで `--refresh-template` を付けてページを差し替える（承認の説明にページが変わることを含める） |
| `files/index.html` の版が合わず batch が拒否される | `get`（`out_dir` 付き）で版を取り直して 2 段目からやり直す。all-or-nothing なので datasets も書かれていない |
| `--template-only` なしで `--rows` を省いて拒否される | 雛形だけなら `--update --refresh-template --template-only --template-if-version <N>`。データも更新するなら `--rows` を付ける |
| 雛形だけの経路に `--rows` や `--asset-url` を付けて拒否される | 外す。データも更新するなら通常の更新フローで `--refresh-template` を付ける |
| 雛形だけの差し替えでデータ公開の承認文（非公開リポジトリ名・金額）で承認を求める、または承認を省く | ページ差し替えの承認（表示が変わる・手での変更が消える）を取る。取れなければ batch の前で止め「未完了（ページ差し替えの承認未取得）」と報告する |
| 雛形だけの差し替えで `summarize.py` を実行する、または完了を summarize で判断する | rows が無いので実行しない。完了は check 文書で判断する |
| `--refresh-template` の 2 段目で `--template-if-version` が無いとエラーになる | `files/index.html` の版を `get` で取って付ける |
| 版を取るときに `files/index.html` の本文を読んでしまう | `out_dir` に保存し、version だけを数値として取り出す |
| 更新の batch が版の不一致で拒否される | `ArtifactData list`（datasets）で版を取り直し、2 段目からやり直す |
| 2 回読んでも check 文書が無いのを成功（または失敗）と読む | 仕様上、合格・未開始・閉じている等を区別できず検証未確認。「未完了（check 未確認・文書なし）」とし、目視の返答でも完了にしない |
| ページを書き込まない更新で check 文書を待つ、または未完了にする | 既定の更新は check を作らないので待たない。代わりに dataset 文書の読み戻しを完了条件にする。`--refresh-template` のときは check も確かめる |
| 承認を取らずに quickstart・アップロードへ進む（自動運転で確認できない場合を含む） | 手順 4 で止めて「未完了（公開範囲の承認未取得）」と報告する。非公開リポジトリ名・金額は、承認なしに Artifact へ載せない |
| 作成時の batch が「既存文書に if_version が無い」として拒否される | Dashboard 型が先に作った文書がある場合がある。その文書の版を `get` で取り、該当エントリに `if_version` を足して再実行する |
| jobs だけの更新が、store に `jobs` が無いとして拒否される | `ArtifactData list` で確かめ、`--add-dataset jobs` に切り替えて 2 段目からやり直す |
| 作成で jobs だけを渡して拒否される | 作成には billing の rows が必要。jobs だけの渡し方は更新（`--update`）に限る |
| `--add-dataset` を付けた dataset が既に store にあり、set が拒否される | `ArtifactData list` で版を取り、`--add-dataset` を外して `--if-version <id>=<N>`（meta なら `jobs_meta=<N>` など）で 2 段目からやり直す |
