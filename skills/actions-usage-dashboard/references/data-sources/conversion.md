# データ源と換算式: 換算式・含有枠の消費の確度・請求画面との差

## 有料分と含有枠の換算式

有料分数は明細ごとに求め、そのあと (day, repo, sku) 単位にまとめる。

```text
paid_i = min(max(netAmount / pricePerUnit, 0), quantity)
```

単価の異なる明細をまとめてから平均単価で割ると有料分数が狂うため、明細ごとに求める。
有料分の `gross` は `grossAmount * paid_i / quantity` で按分する。残りが有料でない分である。

Linux 単価の決め方は次のとおり。

1. その月の正規化後の SKU が `actions linux` の明細のうち、正の `pricePerUnit` の最小値を採る
2. その月に無ければ前月の値を引き継ぐ
3. 換算が必要な行があるのに決まらなければ、エラーで止める

月ごとの単価は出力の `linux_price_per_minute` に記録される。

含有枠の消費分は次の式で求める。

```text
quota_minutes = gross_c / Linux 単価
```

`gross_c` は included 行に割り当てた定価分（有料分に按分した gross を除いた残り）である。
Windows や macOS のように単価が高い SKU は、定価を Linux 単価で割るため、その倍率がそのまま含有枠の消費に反映される。
これが「非公開リポジトリの定価 ÷ Linux 単価」の意味である。

- paid / public_free / dependabot_free / unknown の行は `quota_minutes` が 0
- `billable_minutes` は paid 行の分数だけで、ほかの行は 0
- 含有枠の上限（請求画面の「N min included」）は契約プランで決まる値で、API の出力にもスクリプトにも含まれない。全 org 共通の数字として扱わない

## 含有枠の消費の確度

`summarize.py` は含有枠の消費を、次の条件で「下限」「概算」「確定」に分けて表示する。

| 条件 | 表示 | `breakdown.included` のキー | 残量・割合 |
|---|---|---|---|
| `assume_current_visibility` が真、または included / public_free 行・quota > 0 がある | 約 X 分（概算）。「下限」「以上」は書かない | `approximate: true`、`lower_bound: false` | unknown があれば不明、なければ「約」付きの概算値 |
| 上記以外で unknown がある | X 分以上（下限。区分不明あり） | `lower_bound: true`、`approximate: false` | 不明 |
| 上記以外（unknown なし・分類なし） | 確定値 | どちらも false | 確定値 |

- 対象月に対して billing の取得期間が一部だけ（月初または月末が欠ける。`head_missing` / `tail_missing`）のとき、残量・割合は確度にかかわらず不明（`remaining` / `ratio` が null）にする。未取得の分が欠けた quota から出すと確定値に見えるため。超過分は下限として出す（「以上」）。ダッシュボード雛形の partial と同じ扱い
- 「下限」が成り立つのは、quota が構造上 0 の既定モード（非有料分がすべて unknown）で、unknown 分だけ少なく数えている場合に限る
- `--assume-current-visibility` で分類した quota は、現在の公開範囲と「定価 ÷ Linux 単価」の換算に依存する。上振れも下振れもあり得るため概算とし、下限とは言わない
- `fetch_billing.py` は出力のトップレベルに `assume_current_visibility`（真偽値）を記録する。旧形式の文書（キーなし）は行の内容で判定し、included / public_free 行があれば概算に倒す。値が真偽値以外なら `summarize.py` は止まる
- フラグが偽なのに分類済みの行がある矛盾した文書も、安全側の概算にする
- 分類済みかどうかは、`summarize.py`（`is_classified`）も雛形（`quotaApprox`）も入力の文書全体で判定する（対象月・選択期間では変えない）。旧形式の文書で、対象月が unknown だけでも別の月に分類済みの行があれば概算にする。分類済みの行は分数か quota が正のものだけを数える
- 雛形 `templates/dashboard/index.html` も同じ規則を適用する。`assume_current_visibility` は billing_meta の `assume_current_visibility` 行（`value` が `"true"`）で受け取る（「ページへ渡る値」節。[page-values.md](page-values.md)）。概算のときは、区分不明の有無にかかわらず枠消費の値（タイル・表、無料枠を除いたグラフの凡例・ツールチップ）に「（概算）」を付け、「以上」は付けない。区分不明があるときのグラフ下の注記も概算の文言にする。下限のときは区分不明を含む値に「以上」を付ける。残量は区分不明があれば不明、なければ概算のとき「約」を付ける。この行を持たない meta で作られたダッシュボードは、次の更新で meta が作り直されるまで行の内容だけで判定する

上振れ・下振れの要因（含有枠の消費が請求画面と一致しない理由）:

- 利用時は公開・現在は非公開のリポジトリは、現在値で included に数えるため上振れする。逆に利用時は非公開・現在は公開なら public_free になり下振れする
- 換算式（定価 ÷ Linux 単価）について、docs.github.com に倍率の明記は無い。公式の Actions 課金ページ（確認日 2026-10-28）は SKU ごとの分単価だけを載せる。ただし github.blog の FAQ（標準ランナーは定価で含有分を消費する）と #221 の実測が定価換算を支持する。arm64・slim・GPU の SKU が含有分を消費するかは記載がない。larger runner は含有分を使わず常に課金されると記載がある
- 端数は行ごとに 6 桁で丸める。billing usage API の `quantity` は job ごとに分へ切り上げ済みの値で、スキルは丸め直さない。#221 では端数の寄与は請求画面の表示丸めの範囲内だった
- Dependabot が起動したジョブ（Dependabot graph jobs を含む）は、公式には含有分に数えない。billing usage API の行は通常のジョブと同じ形で見分けられないため、API 経路ではスキルは included に数え、上振れする。`--usage-csv` 経路では workflow_path から Dependabot の更新ジョブを判定して `dependabot_free` に分け、含有枠の消費から除く（#228。Dependabot の PR が起動した通常のワークフローは課金されるため除かない。実 org の 2026-10 の CSV で、更新ジョブを dependabot_free に分けて含有枠から除けることを確認済み。2026-10-28、#232 の後）
- 区分不明（削除済み・権限不足のリポジトリ）の分は quota に入らない。請求画面は削除済みリポジトリの分を含有枠に数える（確定。#221）ため、スキルの値はこの分だけ下振れする

実 org での確認（#138）では、フラグ付きの概算値が請求画面の使用量を約 0.9% 上回った。要因の切り分けは次の「請求画面との差の切り分け（#221）」に記す。

### 請求画面との差の切り分け（#221）

測定日は 2026-10-28。実 org の 2026-10 で、`summarize.py`（`--assume-current-visibility` 付き）の含有枠の消費は請求画面の使用量を約 0.9% 上回った。要因ごとの寄与は次のとおり（比率は請求画面の値に対するもの）。

| 要因 | 寄与 | 確度 | 根拠 |
|---|---|---|---|
| 換算式（定価 ÷ Linux 単価） | 0% | 実測と整合 | 定価換算のときだけ差が Linux の整数分になった。旧来の固定倍率（macOS 10 倍）では、実在する行の組み合わせで差を説明できない |
| 端数処理 | 0%（表示丸めの範囲内） | 実測と整合 | job ごとに分へ切り上げた集計が billing usage の quantity と 23 セル中 22 セルで一致した。切り上げは API の時点で済んでおり、スキルは丸め直さない |
| 公開範囲の誤分類 | 測れない | — | team プランでは audit log API が使えない。events は公開から非公開への変更を記録しない。含有枠の大半を占めるリポは期間中に作られたもので、そこに公開期間があれば差はずっと大きくなるため、誤分類があっても小さなセルに限られる |
| Dependabot ジョブを含有枠に数えている（スキル側の上振れ） | +1.9% | 確定 | 公式は Dependabot ジョブ（Dependabot graph jobs を含む）を含有分に数えない。請求画面の使用量 CSV で、含有枠に当たるリポの該当行は username が `dependabot[bot]`、workflow_path が `dynamic/dependabot/...` だった。billing usage API の行にはこの 2 列が無く、API 経路では見分けられない。#228 で CSV 経路（`--usage-csv`）を追加した（実データでの +1.9% の解消は 2026-10-28 に確認した）。その後、判定を workflow_path の前置一致だけにした（username だけが一致する行は Dependabot の PR が起動した通常の CI で課金される）。この +1.9% は同日に同時刻比較で再測し、整合した（CSV 経路の値と同時刻の API 経路の値の差が、Dependabot の非公開リポの分にほぼ一致した。請求画面の値に対し約 1.7〜1.9%） |
| 削除済みリポジトリの区分不明分を数えていない（スキル側の下振れ） | −0.9% | 確定 | 公開範囲を引けず unknown になる。この分は使用量 CSV にも通常の行として載っていたが、CSV には公開範囲の列が無い。当初は差が閉じることからの逆算で推定していたが、同日に請求画面の min used と同時刻の API の値を比べて確定した（下の「確定の記録」）。今は公開で、使った時点では非公開だったリポの分とは区別できない |
| 合計 | +0.9% | — | 観測値と一致。残差は約 0.006% で、請求画面の表示丸めの内側 |

- 差は含有分の約 0.17% に当たる
- 合計が観測値と一致するのは、請求画面が削除済みリポジトリの分を含有枠に数えているためである（確定。下の「確定の記録」）
- billing usage API の行には公開・非公開を見分ける項目が無い。公開リポの無料分も含有枠の分も discountAmount = grossAmount になる

確定の記録（2026-10-28）:

- 方法: 請求画面の含有枠の消費（「min used」）を読み、同じ時刻に取った billing usage API の値と比べた。API から求めた含有枠の消費から Dependabot の分（請求画面の値に対し 1.9%）を除き、削除済みリポジトリの区分不明分（同 0.9%）を足した
- 結果: 足した値は min used と表示丸め（0.1 分）の範囲で一致した（差 0.0%）。足さない値では 0.9% 下回った。請求画面は削除済みリポジトリの分を含有枠に数えている
- 補足: 同日に先にダウンロードした使用量 CSV 経路（`--usage-csv`。Dependabot の分は dependabot_free として除外済み）の値に削除済みリポジトリの分を足すと、min used を約 0.2% 上回った。CSV は数時間前の取得で、CSV と API で Linux の分が 1 行分ずれていたため。同時刻に取り直せば解消する
- 制約: 「今は公開で、使った時点では非公開だったリポ」の分とは、この比較でも区別できない

過去の日の分数が後から増える:

- 2026-10-28 に billing usage API から取った値と、その後に請求画面からダウンロードした使用量 CSV を（日・リポ・SKU）のセルで突き合わせた。集計中の 10-28 を除いても、全セルの 1% 強（数十セル）で CSV のほうが多かった。多い分は 1 セルあたり最大で約 1% だった
- 含有枠に当たるセルでは 1 件で、差は含有分の約 0.03% だった
- 請求画面と比べるときは、同じ時刻に取った値どうしで比べる。API を取り直せば値は追いつく

出典（確認日 2026-10-28）:

- https://docs.github.com/en/billing/reference/actions-runner-pricing : SKU ごとの分単価（単価比は Linux を 1 として slim 0.33・arm64 0.83・Windows 1.67・macOS 10.33）。job ごとに分へ切り上げ。larger runner は含有分を使えない。`actions_macos` は「macOS 3-core or 4-core（M1 or Intel）」の単一 SKU
- https://docs.github.com/en/billing/reference/product-and-sku-names : REST API で使う SKU 識別子の一覧（`actions_linux` など）。セルフホストの SKU は載っていない。各 SKU の説明文は billing usage API の `sku` の表記と一致しない
- https://docs.github.com/en/billing/concepts/product-billing/github-actions : 倍率（multiplier）の記載なし。larger runner は常に課金。公開リポ・Pages・Dependabot での標準ランナー利用は無料
- https://github.blog/changelog/2025-12-16-coming-soon-simpler-pricing-and-a-better-experience-for-github-actions/ : 標準ランナーは定価（list price）で含有分を消費するとの FAQ の記述。延期された self-hosted 課金の FAQ の中にあり、docs.github.com には同じ記述が無い
- https://docs.github.com/en/code-security/concepts/supply-chain-security/dependabot-on-actions : Dependabot ジョブは含有分に数えない
- https://docs.github.com/en/code-security/concepts/supply-chain-security/dependency-graph-data : Dependabot graph jobs は Actions の分の課金を生じない
- https://docs.github.com/en/organizations/keeping-your-organization-secure/managing-security-settings-for-your-organization/reviewing-the-audit-log-for-your-organization : audit log の API は Enterprise Cloud 向け
- 請求画面の使用量 CSV（Settings → Billing → Usage からダウンロード）: username・workflow_path の列はあるが、公開範囲の列は無い
- 未確認: arm64・slim・GPU が含有分を消費するか（どのページにも明記なし）

## 請求画面と数字が合わない理由

- 当日分（UTC）は集計中で、あとから増える
- 過去の日の分数も、あとから増えることがある（#221 では全セルの 1% 強）。請求画面と比べるときは同じ時刻に取った値どうしで比べる。詳細は「請求画面との差の切り分け（#221）」
- Actions の分数について、請求画面と billing usage API の更新間隔・時差は docs.github.com に記載が見つからず、**未確認**である（確認日 2026-10-23。確認したページは末尾の「出典」節。[permissions-sources.md](permissions-sources.md)）。ずれる可能性は想定しておく
  - 参考: 公式に更新時間が書かれているのは artifact storage の「6〜12 時間以内」だけで、minutes には当てはまらない
  - 参考: 詳細な利用レポートは Web UI 専用で、REST API は集計済みの情報だけを返す
- 公開範囲は取得時点の値しか取れない。期間中に公開・非公開を切り替えたリポジトリは、過去月の included / public_free が実態とずれる。誤分類で quota が消えたり過大になったりするのを避けるため、既定では非有料分を `unknown` にして quota に数えない。切り替えが無いと保証できる場合だけ `--assume-current-visibility` を付ける。`public` は `public_free`、`private` / `internal` は `included` に確定する
- 含有枠の消費を下限と言える条件と上振れの要因は「含有枠の消費の確度」を参照する
- 削除済みのリポジトリや権限不足で公開範囲を引けないリポジトリは、オプションを付けても `unknown` のままになる
- 有料分は公開範囲ではなく `netAmount` から判定するため、この影響を受けない
