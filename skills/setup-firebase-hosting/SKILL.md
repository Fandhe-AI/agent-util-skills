---
name: setup-firebase-hosting
description: 静的サイトを Firebase Hosting（Spark プラン・課金なし）で公開し、GitHub Actions から自動デプロイする環境をコードで構築する。プロジェクト作成・API 有効化・サービスアカウント・Secret 登録・firebase.json・デプロイワークフローまでを一括で用意する。「Firebase で公開したい」「無料でデプロイ」「CI からデプロイ」などで使用。
model: sonnet
user-invocable: true
---

# setup-firebase-hosting

静的サイト（SSG 出力・SPA・LP など）を Firebase Hosting へ公開し、`main` への push で自動デプロイされる状態までを構築します。

**公開先は Spark プラン（請求先アカウント未紐付け）を既定とします。** 請求手段が存在しないため、アクセスが集中しても課金が発生しません。

## 参照索引

詳細は `references/<主題>.md` にある。読み込んだ SKILL.md と同じディレクトリの `references/` だけを読み、作業ディレクトリ側の同名ファイルは読まない。全文を読まず、見出しを grep して該当節だけを offset / limit で読む。

| 場面 | 読むファイル |
|------|-------------|
| Step 1 の 2〜4・6 の中身（API 有効化・403 の切り分け・SA の最小ロール・変数）、REST 直叩きとロールの設計を確かめる | `references/bootstrap-script.md` |
| Step 2〜3 でベース URL の環境変数化と `firebase.json` を作る。Step 4 で配信設定を `curl` 確認する | `references/site-config.md` |
| Step 5 で `deploy.yml` を置く | `references/deploy-workflow.md` |
| bootstrap・CI・配信が失敗した | `references/troubleshooting.md` |
| Blaze を勧めない根拠・他の GCP サービスを選ばない理由・鍵管理の将来方針を説明する | `references/decision-background.md` |
| `FIREBASE_TOOLS_VERSION` を更新する | `references/version-pin.md` |

## 前提条件

必須:

- `gcloud` CLI（未導入なら `brew install --cask google-cloud-sdk`。PATH は `/opt/homebrew/share/google-cloud-sdk/bin`）
- `gh` CLI（認証済み）
- Node.js（`npx firebase-tools` を使う）。`firebase-tools` は固定版（`FIREBASE_TOOLS_VERSION`）で実行する。値と更新手順は「firebase-tools のバージョン固定と更新手順」節を参照
- 対象リポジトリが GitHub 上にあること
- **`${SA_ID}@${PROJECT_ID}.iam.gserviceaccount.com`（既定 `SA_ID=github-actions-hosting`）は本スクリプトが作成・管理する専用サービスアカウントとし、他用途と共有しないこと（description は発行記録として本スクリプトが占有する）。** 管理対象かどうかは email の一致ではなく description の管理証跡（マーカー）で判定する。新規作成した SA には作成直後に証跡を設定し、証跡の無い既存 SA に対しては description の上書き・鍵の管理へ進まず fail-closed で停止する（本スクリプト専用として引き受ける場合のみ `ADOPT_EXISTING_SA=true` で明示的に採用する）。鍵の自動ローテーション（後述）の削除対象は「この SA の description（GCP 側の発行記録）に記録された鍵」だけに限定され、記録に無い鍵は削除されず一覧表示に留まる（fail-safe）

対象サイトの条件:

- **完全な静的サイト**であること（サーバー処理・API・DB を持たない）。動的処理が要るなら Cloud Run 等を検討する（`references/decision-background.md` の「他の GCP サービスを選ばない理由」参照）
- ビルドコマンドを 1 つ叩けば出力ディレクトリ（`dist/` 等）が完成すること

## 最初にユーザーへ確認すること

### 1. Firebase 利用規約の承諾（**Google アカウントにつき 1 回・コンソールでしか行えない**）

未承諾だと後続の `addFirebase` が `403 PERMISSION_DENIED` で落ちます。**先に済ませてください。** 公式ドキュメントに明記された仕様上の制約です。

> "Accepting the Firebase Terms is not possible using the Firebase CLI, REST API, or Terraform. It can only be done using the Firebase console."
> — [Get started with Firebase using an existing Google Cloud project](https://firebase.google.com/docs/projects/use-firebase-with-existing-cloud-project)

https://console.firebase.google.com/ を開き、任意のプロジェクトを 1 つ作るか既存プロジェクトへ Firebase を追加して規約に同意します。

**この 403 は IAM 権限不足と同じメッセージ（`The caller does not have permission`）を返すため区別がつきません。** 切り分けは次で行えます。

```bash
curl -sS -X POST "https://cloudresourcemanager.googleapis.com/v1/projects/<PROJECT_ID>:testIamPermissions" \
  -H "Authorization: Bearer $(gcloud auth print-access-token)" \
  -H "x-goog-user-project: <PROJECT_ID>" -H "Content-Type: application/json" \
  -d '{"permissions":["firebase.projects.update","resourcemanager.projects.get","serviceusage.services.enable","serviceusage.services.get"]}'
```

4 つすべてが返るのに `addFirebase` が 403 なら、原因は規約未承諾です。

### 2. プラン（Spark / Blaze）

既定は **Spark**。「勝手に課金されない」ことを最優先するなら唯一の選択肢です。

| | Spark | Blaze |
|---|---|---|
| 課金 | 請求手段が存在しない（構造的に 0 円） | 無料枠超過分を従量課金（$0.15/GB） |
| 無料枠 | ストレージ 10 GB・転送 10 GB/月 | 同じ |
| 枠を超えたら | 短い猶予後にサイト無効化、**翌月まで復旧しない** | 停止しないが**請求額に上限がない** |

**Blaze には上限を強制する手段がありません。** 3 つとも使えないことを確認済みです。

上限を強制できない 3 つの理由と被害の非対称性は、ユーザーが Blaze を求めたとき・理由を問われたときに `references/decision-background.md` の「Blaze に上限を強制する手段が無い理由」を読む。

### 3. サイト ID

**公開 URL は Hosting サイト ID から決まります（プロジェクト ID ではありません）。** 1 プロジェクトに複数サイトを置けるため両者は独立です。汎用プロジェクト配下にアイデア名のサイトを置く運用ができます。

- プロジェクト `myorg-notes` + サイト `notes` → `https://notes.web.app`

サイト ID は全 Firebase で一意です。使用済みなら別の ID を選びます。

### 4. 独自ドメインを使うか

`<site>.web.app` なら完全に 0 円で DNS 操作も不要です。独自ドメインを使う場合、**DNS レコード登録がレジストラ側の UI 操作として残ります**。Cloud DNS を使えばコード管理できますが、$0.20/ゾーン/月の有料サービスで請求先アカウントが必須になり、**Spark の保証が失われます**。

SEO を積む予定があるなら早めに決めてください。ドメイン移行でコード変更は不要（後述の環境変数化）ですが、検索エンジンに蓄積した評価はリセットされます。

## 手順

### Step 1: bootstrap スクリプトを配置して実行する

`scripts/bootstrap-firebase.sh` を対象リポジトリの `tools/bootstrap-firebase.sh` へコピーし、冒頭のプレースホルダを書き換えます。デプロイワークフローと再実行がこのパスを前提にします。

```bash
PROJECT_ID=__PROJECT_ID__      # 例: myorg-<project>
SITE_ID=__SITE_ID__            # 例: <idea>。公開 URL は https://<SITE_ID>.web.app
GITHUB_REPO=__OWNER__/__REPO__ # Secret / 変数の登録先
```

**書き換えないまま実行すると先頭の安全弁で止まります。** `PROJECT_ID` のプロジェクトが存在しなければ**新規作成する**挙動のため、プレースホルダのまま走らせると意図しないプロジェクトができるためです（実際にやりました）。

```bash
gcloud auth login                 # ブラウザ認証（初回のみ・自動化不可）
bash tools/bootstrap-firebase.sh  # 冪等。再実行しても安全
```

スクリプトが行うこと:

- **手順 1**: GCP プロジェクトを確認・作成（**請求先アカウントを紐付けない = Spark 固定**）し、`billingEnabled` が `False` と判定できなければ **fail-closed で停止**する（未紐付けと決めつけない）。意図的に Blaze で進める場合のみ `ALLOW_BLAZE=true` を付けて明示的に承認する
- **手順 5**: 新規鍵を発行 → 鍵 ID を発行記録（専用 SA の description。GCP 側の記録で、書き換えに GCP IAM の書き込み権限を要する）へ追記 → `gh secret set FIREBASE_SERVICE_ACCOUNT` → 登録成功後、**発行記録にある旧 USER_MANAGED 鍵のみを削除**（10 個上限対策の世代交代）。SA 鍵自体にはメタデータが無く「本スクリプトが発行した鍵か」を鍵単体では検証できないため、削除権限の根拠を GCP 側の発行記録に限定する。GitHub 側で編集可能な情報（Actions 変数等）は、改ざんが実行者の GCP 権限を通じて有効鍵の失効へ波及するため削除根拠にしない。記録に無い鍵（手動発行・他ツール発行の可能性）は削除せず一覧表示してユーザー判断に委ねる（fail-safe）。記録への追記は Secret 登録より先・旧鍵の削除は登録成功後に行い、さらに Secret 登録が完了する前に異常終了した場合は今回発行した鍵自体を削除してロールバックする（今回の鍵は確実にこの実行の所有物のため。失敗のたびに利用不能な有効鍵が蓄積しない）。鍵数が GCP 上限（USER_MANAGED 10 個）に達している場合は発行記録にある旧鍵（最後に記録した鍵 = 現行 Secret が指す可能性が高い鍵を除く）のみを先に削除して空きを作り、記録にある鍵で空きを作れなければ削除せず停止して手動整理を案内する。無効化したい場合は `ROTATE_EXISTING_KEYS=false` を指定する（上限到達時の事前削除にも適用され、その場合は削除せず停止して手動整理を案内する）。最後に**手元の鍵ファイルを削除**（trap で異常終了時も）

スクリプトの上記以外の処理（2〜4・6: API 有効化・Firebase 追加と 403 の切り分け・SA の最小ロール・変数と `.firebaserc`）と、REST 直叩き・ロール設計の理由は、`references/bootstrap-script.md` の「スクリプトが行うこと（2〜4・6）」「REST API とロールの設計」を読む。

### Step 2: ベース URL をビルド時の環境変数にする

canonical・OGP・sitemap・JSON-LD の絶対 URL は 1 箇所から生成し、**固定値を書かない**でください。独自ドメインへ移行してもコード変更が不要になります。

Rust の例（`BASE_URL` と `build.rs` の `rerun-if-env-changed`）は `references/site-config.md` の「Step 2: ベース URL の例（Rust）」を読む。

他のスタックでも同様に、**ビルドキャッシュが環境変数の変更を検知する**ことを確認してください。

### Step 3: firebase.json を作る

`firebase.json` の雛形と守るべき点（`trailingSlash`・`headers` の評価順・`immutable` の禁止・Service Worker・無限リダイレクト・エミュレータのポート）は、Step 3 を実行するとき必ず `references/site-config.md` の「Step 3: firebase.json」を読む。

### Step 4: ローカルで配信設定を検証する（GCP アカウント不要）

`firebase emulators:start` は**本番と同じ superstatic エンジン**で `firebase.json` を解釈します。デプロイ前にここで確定できます。

```bash
# firebase-tools は固定版でのみ実行する（未固定 npx はレジストリ乗っ取り時の
# 任意コード実行経路になる）。正の定義箇所・更新手順は下記
# 「firebase-tools のバージョン固定と更新手順」節を参照。
FIREBASE_TOOLS_VERSION="15.27.0"   # 正の定義箇所。更新手順は下記節を参照
npx --yes "firebase-tools@${FIREBASE_TOOLS_VERSION}" emulators:start --only hosting --project demo-<name> || {
  echo "エラー: firebase-tools@${FIREBASE_TOOLS_VERSION} の実行が失敗しました（該当版の不存在・レジストリ障害等、原因は問わない）。未固定 npx firebase-tools へのフォールバックは行わない。原因を確認してから再実行する。" >&2
  exit 1
}
```

エミュレータ起動後の `curl` での確認項目は `references/site-config.md` の「Step 4: curl で確認する項目」を読む。

### Step 5: デプロイワークフローを置く

**デプロイ対象ブランチは対象リポジトリの既定ブランチへ必ず合わせてください（必須の置き換え項目）。** 本スキルの例・説明は既定ブランチを `main` と表記します。`gh repo view <owner>/<repo> --json defaultBranchRef -q .defaultBranchRef.name` で実際の既定ブランチを確認し、`master` 等 `main` 以外の場合は workflow 生成時に例中の `main` / `refs/heads/main`（`on.push.branches`・`deploy` job の `if`・デプロイ step の `if`）をすべて置き換えます。置き換えないと、マージしても本番デプロイが一度も実行されません。

**runner は組織の runner-policy（[Fandhe-AI/actions](https://github.com/Fandhe-AI/actions) の `docs/runner-policy.md`）に従います。public リポジトリは GitHub ホステッド runner（`ubuntu-latest` 等）を使い、`pull_request` で未信頼コードを self-hosted 上で実行しません。** private リポジトリで self-hosted を使う場合も、`pull_request_target` の使用や secret を扱う job との信頼境界には注意し、runner-policy.md の手順に従ってください。

**`build` job と `deploy` job を分離しています。** `pull_request` では PR 側の未信頼コード（`cargo run` / `cargo test`）が実行されるため、この job には write 権限のトークンも Firebase の secret も渡しません（`persist-credentials: false` で `actions/checkout` の資格情報も残しません）。`checks: write` や `FIREBASE_SERVICE_ACCOUNT` を扱う `deploy` job は `push: main` と `workflow_dispatch` のみで実行します。同一 job・同一イベントで未信頼コードと書き込み権限トークンを同居させると、悪意ある PR がビルド中に `GITHUB_TOKEN` や secret を窃取・悪用できてしまうためです。

**`pull_request` では `build` job のみ実行し、プレビューデプロイは行いません。** PR 起動の workflow に `FIREBASE_SERVICE_ACCOUNT` や write 権限の `GITHUB_TOKEN` を渡すと、悪意ある PR（`firebase.json` の predeploy hook 改変等）による secret 窃取の攻撃面が生まれるためです。この結果、**PR の内容は build job の成功をもって確認し、実際の配信結果はマージ後の本番デプロイで確認します**（セキュア・バイ・デフォルトを優先した意図的な制約です）。プレビューデプロイが必要になった場合も、PR 起動の job には secret・write 権限を渡さない構成（信頼境界の再設計）を先に検討してください。

`deploy.yml` の例（Rust + wasm。ビルド部分は対象プロジェクトに合わせて差し替える）は、Step 5 で実際にファイルを置くとき `references/deploy-workflow.md` を読む。上記の置き換え・分離・secret を渡さない方針は例より優先する。

設計上の要点:

- **PR 起動 workflow には secret・write 権限を渡さない。** `pull_request` イベントで動く job は PR 側の未信頼コードを実行しうるため、`FIREBASE_SERVICE_ACCOUNT` 等の secret や write 権限の `GITHUB_TOKEN` を持たせない。deploy job は `push: main` と `workflow_dispatch` に限定する
- **live デプロイは `github.ref == 'refs/heads/main'`（既定ブランチの ref）でもゲートする。** イベント種別の条件だけだと `workflow_dispatch` を既定ブランチ以外から実行したときに live へデプロイできてしまう。トリガーを絞った後も ref ゲートを防御多層として必ず入れる（既定ブランチが `main` 以外なら ref も併せて置き換える）
- 例の YAML 側の検証（デプロイ先が未設定なら落とす・ドメインはリポジトリ変数と突き合わせる・パスフィルタ）は `references/deploy-workflow.md` の「設計上の要点（YAML の検証）」を読む

### Step 6: CI 経由で実際にデプロイされることを確認する

**ローカルからの `firebase deploy` が通っても、CI 経路が通る証明にはなりません。** PR を 1 本作り、`build` job（ビルド・テスト・出力検証）が緑になることを確認してください。そのうえでマージし、`deploy` job が実行されて本番チャンネルが更新されることを確認します（PR ではプレビューデプロイを行わない構成のため、配信結果の確認はマージ後に行います）。

```bash
# 固定版は Step 4 と同一値（FIREBASE_TOOLS_VERSION）。コードフェンスは独立シェルで
# 実行され得るため、このフェンス内でも代入を実行行に先行させる。
FIREBASE_TOOLS_VERSION="15.27.0"   # 正の定義箇所は「firebase-tools のバージョン固定と更新手順」節
npx --yes "firebase-tools@${FIREBASE_TOOLS_VERSION}" hosting:channel:list --project <project-id> --site <site-id> || {
  echo "エラー: firebase-tools@${FIREBASE_TOOLS_VERSION} の実行が失敗しました（該当版の不存在・レジストリ障害等、原因は問わない）。未固定 npx firebase-tools へのフォールバックは行わない。原因を確認してから再実行する。" >&2
  exit 1
}
```

`live` の Last Release Time が CI 実行時刻に更新されていれば完了です。

## firebase-tools のバージョン固定と更新手順

**Why**: `npx firebase-tools` をバージョン未固定で実行すると、npx はローカルキャッシュに無い場合レジストリのその時点の最新版を確認なしで即時取得・実行する。`firebase-tools`（firebase/firebase-tools）パッケージが乗っ取られた場合、これは任意コード実行の経路になる。exact 版（`X.Y.Z`。dist-tag・`^`/`~` レンジは禁止）への固定が信頼アンカーになる。

固定版の決め方と更新手順（`FIREBASE_TOOLS_VERSION` を 2 つのフェンスで同一コミット更新する・テストで検証する）は、固定版を更新するとき `references/version-pin.md` を読む。

**fail-closed**: 固定版が解決できない場合（該当版の不存在・レジストリ障害等どの原因でも）は `npx` が非ゼロ終了し停止する。未固定 `npx firebase-tools` へのフォールバック再試行は行わない。

**参考**: `bootstrap-firebase.sh`（Step 1 で実行するスクリプト）は Firebase 追加・サイト作成を firebase CLI ではなく REST API を `gcloud` のトークンで直接叩く設計であり、npx 実行行は持たない（本節の対象外）。

## よくある失敗と原因

bootstrap・CI・配信が失敗したときは `references/troubleshooting.md` の症状と原因の表を引く。

## 自動化できない操作

| 操作 | 理由 |
|------|------|
| `gcloud auth login` | ブラウザ同意。Google アカウントにつき 1 回 |
| Firebase 利用規約の承諾 | **コンソール専用**（公式ドキュメントに明記） |
| 独自ドメインの DNS レコード登録 | レジストラ側の操作。Cloud DNS は有料で Spark の保証が失われる |

## sandbox 環境での実行

`bootstrap-firebase.sh` は `gcloud auth login` のブラウザ認証・GCP/Firebase API 呼び出し・`gh secret set` などネットワーク越しの認証操作を必須とするため、sandbox（ネットワーク制限下）では実行できない。認証済みのローカル端末または CI 上で実行する。`firebase.json` の作成やローカル検証（Step 3-4）はネットワーク不要なため sandbox でも実行できる。このスキル自体は `.git`・`.agents`・`.codex` へ書かない（コミット・PR は `create-commit` / `create-pr` に任せる）。Codex の対話セッションでは承認による昇格を求める。`codex exec` のように昇格要求が出ない環境では、実行できなかったことを報告して止める（案内は、必要な権限を許可した permissions プロファイルで実行し直すか、ユーザーが自分で実行する）。

## 関連

- 構築後の運用（データ鮮度チェック等の週次 CI）は各プロジェクトで用意する
- コミット・PR は `create-commit` / `create-pr` を使う
