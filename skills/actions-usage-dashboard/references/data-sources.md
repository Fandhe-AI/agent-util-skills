# データ源と換算式

このスキルが扱うデータ源、項目の対応、含有枠の換算式、請求画面と数字がずれる理由、必要な権限をまとめる。
記述の正はスクリプトの実装である。仕様を変えるときはスクリプトと本書を同時に直す。

本書は索引である。本文は主題ごとに [`data-sources/`](data-sources/) へ分けてある。必要な節のファイルだけを開く。

## 主題と読むファイル

| 主題 | 内容 | ファイル |
|---|---|---|
| データ源の概要・料金区分 | データ源と担当スクリプトの表、`charge_class` の 6 値、日付と期間の規約（UTC・取得範囲・24 か月・入力サイズ） | [overview.md](data-sources/overview.md) |
| billing usage API・使用量 CSV | 取得先と取り込む明細、項目と出力列の対応、`--usage-csv` の列・SKU 写像・Dependabot・セルフホスト行の扱い | [billing.md](data-sources/billing.md) |
| 換算式・含有枠の消費の確度・請求画面との差 | 有料分と含有枠の換算式、概算と下限の規則、請求画面との差の切り分け（#221）、数字が合わない理由 | [conversion.md](data-sources/conversion.md) |
| jobs API（セルフホスト） | セルフホスト判定と集計、二重計上を避ける理由、取得範囲と上限、キャッシュ、レート制限と終了コード | [jobs-api.md](data-sources/jobs-api.md) |
| 推定モード | `--estimate` の抜き取り・配分・試し取り・打ち切りの仕様 | [jobs-estimate.md](data-sources/jobs-estimate.md) |
| 推定モードの実測との比較 | 実測との比較（#199）、実測との比較（#205）、#218 の変更後の再測。数値は書き換えない記録 | [jobs-estimate-measurements.md](data-sources/jobs-estimate-measurements.md) |
| 必要な権限・出典・確認状況 | 用途ごとの権限、公式文書の出典、確認日、取得状況（確認済みと未確認の区別）、関連ファイル | [permissions-sources.md](data-sources/permissions-sources.md) |
| ページへ渡る値 | ダッシュボードへ付帯情報を渡す `billing_meta` / `jobs_meta` の行の形 | [page-values.md](data-sources/page-values.md) |

## 節名から引く

本文中の「〜節」の指し先。

| 節名 | ファイル |
|---|---|
| 概要・日付と期間の規約 | overview.md |
| billing usage API・項目と出力列の対応・使用量 CSV | billing.md |
| 有料分と含有枠の換算式・含有枠の消費の確度・請求画面との差の切り分け（#221）・請求画面と数字が合わない理由 | conversion.md |
| jobs API（セルフホスト）・判定と集計・二重計上を避ける理由・取得範囲と上限・キャッシュ・レート制限と終了コード | jobs-api.md |
| 推定モード | jobs-estimate.md |
| 実測との比較（#199）・実測との比較（#205）・#218 の変更後の再測 | jobs-estimate-measurements.md |
| 必要な権限・出典・関連 | permissions-sources.md |
| ページへ渡る値 | page-values.md |
