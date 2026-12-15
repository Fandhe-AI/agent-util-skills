# データ源と換算式: billing usage API・使用量 CSV

## billing usage API

取得先は `GET organizations/<org>/settings/billing/usage?year=<Y>&month=<M>` で、月ごとに 1 回呼ぶ。
`product` が `actions` かつ `unitType` が `minutes` の明細だけを取り込む。
数値項目が有限の非負数でなければ取得を止める（部分ファイルは書かない）。

### 項目と出力列の対応

| API の項目 | 出力列 | 扱い |
|---|---|---|
| `date` | `day` | UTC の日に直す |
| `quantity` | `minutes` | 区分ごとに分ける |
| `grossAmount` | `gross_usd` | 定価。区分ごとに按分する |
| `discountAmount` | （直接は使わない） | 出力の `discount_usd` は `gross_usd - net_usd`（負なら 0）から求める |
| `netAmount` | `net_usd` | 有料分数の判定にも使う |
| `pricePerUnit` | （出力しない） | 有料分数の換算と Linux 単価の決定に使う |
| `repositoryName` | `repo` | 先頭の `<org>/` を外す。空なら `(unattributed)`（区分は常に `unknown`） |
| `sku` | `sku` / `runner_type` | `runner_type` は SKU を正規化して照合（`linux`+`arm` は `ubuntu-arm`、`linux` は `ubuntu`、`macos`、`windows`、該当なしは `other`） |
| `product` / `unitType` | （取り込み条件） | 上記の絞り込みだけに使う |

公開範囲 `visibility` は billing usage に無く、`orgs/<org>/repos` から取得時点の値を取る。

## 使用量 CSV（`--usage-csv`）

billing usage API の明細には、起動した利用者もワークフローも無く、Dependabot の分を見分けられない。
請求画面からダウンロードする**詳細の**使用量レポート（CSV）には `username` と `workflow_path` があり、`workflow_path` で見分けられる（#221 の切り分けで確認、#228 で取り込み）。
`fetch_billing.py --usage-csv <path>` は、billing usage API を呼ばずにこの CSV から同じ形（`schema_version 1`・`source: "billing"`）の rows を作る。公開範囲だけは CSV に無いため、従来どおり `orgs/<org>/repos` を gh で取る（`--assume-current-visibility` の扱いも同じ）。

| CSV の列 | 出力列・用途 | 扱い |
|---|---|---|
| `date` | `day` | UTC の日に直す |
| `product` / `unit_type` | （取り込み条件） | 大小文字を無視して `actions` かつ `minutes` だけ |
| `sku` | `sku` / `runner_type` | 下の写像表で API の表記にそろえてから、API 経路と同じ規則で `runner_type` を決める。セルフホストの SKU の行は除く |
| `quantity` | `minutes` | 区分ごとに分ける |
| `applied_cost_per_quantity` | （出力しない） | API の `pricePerUnit` に相当。有料分数の換算と Linux 単価の決定に使う |
| `gross_amount` / `discount_amount` / `net_amount` | `gross_usd` / `discount_usd` / `net_usd` | API 経路と同じ（`discount_amount` は任意） |
| `repository` | `repo` | 先頭の `<org>/` を外す。空なら `(unattributed)` |
| `organization` | （取り込み条件・必須） | Actions の分の行で、空か `--org` と違う（大小文字は無視）ものがあれば止める。行の出どころを確かめられないため、捨てて続けない（エラー文は行番号だけで、org 名は出さない） |
| `username` / `workflow_path` | （判定と件数にだけ使う） | 下の Dependabot の判定。**値は出力のどこにも書かない** |

- 列名は公式文書（https://docs.github.com/en/billing/reference/billing-reports ）のフィールド表の名前で、前後の空白と大小文字だけを吸収する。別名表は持たず、違えば推測で合わせず止める
- 必須列（`organization` を含む）が無い、集計レポート（`username` / `workflow_path` が無い）、`organization` が空か `--org` と違う Actions の行がある、数値が空・非数・非有限・負、集計後の値（分数の合計・quota など）が有限でない、ファイルが通常ファイルでない、`MAX_CSV_BYTES`（64 MB）または `MAX_CSV_ROWS`（100 万行）を超える、のいずれかは何も書かず終了コード 1 で止まる。エラー文は行番号と列名だけを出し、セルの値は出さない。出力の JSON は `allow_nan=False` で書き、`Infinity` / `NaN` を書かない
- Dependabot の判定: `workflow_path` が `dynamic/dependabot/` で始まる行だけ（Dependabot の更新ジョブ）。判定した明細は、`netAmount` が正の部分（有料分）を `paid` に残し、残りの非有料分を `dependabot_free` にする（`quota_minutes` と `billable_minutes` は 0）
- `username` が `dependabot[bot]` でも `workflow_path` が通常のワークフロー（`.github/workflows/*.yml`）の行は、Dependabot の PR が起動した通常の CI で、課金される。公式文書が含有分に数えないと書くのは Dependabot ジョブ（更新ジョブ・Dependabot graph jobs。出典は「含有枠の消費の確度」節。[conversion.md](conversion.md)）で、Dependabot の PR が起動したワークフローまで無料とは書いていない。この行は通常の行として公開範囲どおりに分類し、件数と分数だけを記録する。`workflow_path` が空で `username` だけが一致する行も、根拠が無いので無料扱いしない。#231 の時点では `username` の一致でも無料扱いしており、実 org の CSV で Dependabot と判定した分の大半がこの通常の CI だった
- 判定の記録は件数と分数だけ。出力のトップレベルに `"input": "usage_csv"` と `"dependabot": {rule, items, minutes, pr_workflow_items, pr_workflow_minutes}`（`pr_workflow_*` は Dependabot の PR が起動した通常のワークフロー）を書き、`warnings` に「Dependabot の更新ジョブを N 明細・m 分と判定し…通常のワークフロー K 明細・k 分（無料扱いしない）…」を入れる。N が 0 でも書く（判定が動いたことを示す）

セルフホストの SKU の除外:

- `sku` を正規化（小文字化・`_` と `-` を空白に）して空白を詰めた名前が `selfhosted` を含む行（実 CSV で `actions_self_hosted_linux` を観測。公式の SKU 一覧 https://docs.github.com/en/billing/reference/product-and-sku-names には無いため、固定の一覧ではなく名前の一致で判定する）を、Dependabot の判定より前に除く。billing usage API はセルフホストの明細を返さないため、除くと API 経路と同じく GitHub ホストだけになる。残すと `runner_type` が名前の `linux` から `ubuntu` になり、セルフホスト分（`fetch_jobs.py` の rows）と二重に数える
- Dependabot の更新ジョブがセルフホストで動いた行も同じく除く。Dependabot の件数・分数には入れず、セルフホスト側の内数として数える
- 記録は件数と分数だけ。出力のトップレベルに `"self_hosted_excluded": {items, minutes, dependabot_items, with_amount_items}` を書き、1 件以上なら `warnings` に件数・分数を入れる。`gross_amount` か `net_amount` が正の行（`with_amount_items`）があれば、その金額を rows に入れていない旨を別の warning にする（件数だけで、金額は出さない）。セルフホストの課金は延期されており（出典は github.blog の changelog）、始まれば金額付きの行が出うる
- セルフホストの行の日付も「CSV が覆う日」に数える（その日の GitHub ホストの利用が 0 であることは事実）

SKU の写像（CSV の表記 → API の表記）:

| CSV の `sku` | 出力の `sku` | `runner_type` |
|---|---|---|
| `actions_linux` | `Actions Linux` | `ubuntu` |
| `actions_linux_slim` | `Actions Linux Slim` | `ubuntu` |
| `actions_linux_arm` | `Actions Linux ARM` | `ubuntu-arm` |
| `actions_windows` | `Actions Windows` | `windows` |
| `actions_macos` | `Actions macOS 3-core` | `macos` |

- 照合は前後の空白を除いた小文字で行う。写像の値は実 org の billing usage API の出力で観測した表記である。公式の SKU 一覧（product-and-sku-names）の説明文（`Actions Linux runners` など）は API の表記と一致しないため、根拠にしない
- `actions_macos` は公式の SKU 単価表（https://docs.github.com/en/billing/reference/actions-runner-pricing ）で「macOS 3-core or 4-core（M1 or Intel）」の単一 SKU・単一単価で、コア数は SKU として分かれていない。`Actions macOS 3-core` はこの単一 SKU に API が付ける表示名として採り、実際のコア数を表すものではない。API の `Actions macOS 3-core` と CSV の `actions_macos` の単価が一致するかの実データでの照合は**未実施**
- 写像に無い SKU（larger runner・`actions_windows_arm` など、API の表記を確かめていないもの）は、API 経路の未知 SKU と同じく名前のまま通し、`runner_type` は名前のキーワードで決める（該当なしは `other`）。黙って通さず、`warnings` に明細数と SKU 名（識別子の形の名前だけ、最大 10 種。ほかは種類数）を出す。表記が分かれば写像表（`fetch_billing.py` の `CSV_SKU_TO_API`）に足す
- Linux 単価の決定（「有料分と含有枠の換算式」節。[conversion.md](conversion.md)）は写像後の `sku` で行う。写像の前後とも正規化後は `actions linux` になる
- 詳細レポートの期間は最大 31 日。CSV の日付範囲が `--since` の月初から `--until` の月末（当月は今日）までを覆わないと、warning で「範囲外の日は 0 ではなく未取得」と知らせる
- CSV 経路は API 経路の代わりで、同じ期間の API の rows と一緒に summarize.py へ渡すと「同じ source の重複」で止まる。期間をまたいだ併用はしない
- CSV のダウンロードには請求画面を見られる権限が要る（billing usage API の権限は要らない）。CSV は非公開リポジトリ名・利用者名・金額を含むため、作業ツリーの外に置いてコミットしない
- 実 org の CSV で、公式のフィールド表の列名で読み込めることは確認した。そのとき見つかった SKU 表記の違い・セルフホストの行・Dependabot の判定の誤りは本節の規則で直した。修正後の実データでの再実行と請求画面との再照合は**未確認**（修正は合成データでの回帰テストだけ）
