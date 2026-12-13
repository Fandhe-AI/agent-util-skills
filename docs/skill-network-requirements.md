# スキルのネットワーク・sandbox 実行要件

本リポジトリが上流ソースとして管理する `skills/` 配下の 7 スキルについて、ネットワーク
越しの操作を要するか・sandbox（ネットワーク制限下の実行環境）で完走できるかをまとめる。
`create-html-report` / `setup-firebase-hosting` の判定は移設元
[Fandhe-AI/agent-cli-skills](https://github.com/Fandhe-AI/agent-cli-skills) の
`docs/sandbox-tls.md` に記載された値を引き継ぐ。`create-pitch-deck` / `create-design-doc` /
`setup-github-pages` / `actions-usage-dashboard` / `secure-fill` は本リポジトリで新規に作成したスキルのため、継承元を持たず本ファイルが判定の正典となる。

## 判定一覧

| スキル | 判定 | 根拠 |
|--------|------|------|
| `create-html-report` | 不要（既定フローはワークスペース内完結、任意の出力先指定でワークスペース外へ書き込み得る） | renderer（`scripts/render_report.py`）は純ローカルの Python でネットワーク呼び出しはない。既定出力先 `_/reports/` はワークスペース内だが、`--output <path>` に絶対パスや `../` を含む相対パスを指定した場合はワークスペース外へも書き込み得るため、単純な「不要」ではなくこの判定値を使う |
| `setup-firebase-hosting` | 一部要 | `scripts/bootstrap-firebase.sh`（GCP/Firebase 認証・API 呼び出し・`gh secret set` 等）はネットワーク必須。`firebase.json` の作成やローカル検証（Step 3〜4 相当）はネットワーク不要 |
| `create-pitch-deck` | 一部要 | 生成（`scripts/build_slides.py`）は標準ライブラリのみでネットワーク不要。検証（`scripts/validate_slides.py`）は Playwright（Chromium）を起動するローカル処理でページロード時の外部通信は行わない。初回の venv セットアップ（`pip install playwright` と `playwright install chromium` のブラウザ本体ダウンロード）のみネットワークを要する |
| `create-design-doc` | 一部要 | 生成・検証（`scripts/capture_screenshot.py` / `scripts/check_overflow.py`）は Playwright（Chromium）を起動するローカル処理でページロード時の外部通信は行わない。初回の venv セットアップ（`pip install playwright` と `playwright install chromium` のブラウザ本体ダウンロード、100MB超）のみネットワークを要する |
| `actions-usage-dashboard` | 要 | `scripts/fetch_billing.py` が `gh api`（billing usage API と org のリポジトリ一覧）で github.com へのネットワークアクセスを必須とする（`--usage-csv` 指定時は billing usage API を呼ばず、リポジトリ一覧だけを `gh api` で取る）。`scripts/fetch_jobs.py` も `gh api`（`orgs/{org}/repos`・`repos/{o}/{r}/actions/runs`・`.../runs/{id}/jobs`・`rate_limit`）で同様に必須とし、`--cache` の指定先にキャッシュを書く。ワークスペース外への書き込みは `--out` / `--cache` の指定先次第。`scripts/summarize.py` は `--plan` 未指定時に `gh api orgs/<org>` でプラン名を取るためネットワークが必要（`--plan` 指定時は不要）で、ファイルは書かない |
| `setup-github-pages` | 要 | `gh repo view`（既定ブランチ解決）・`cargo install --git`（github.com の fandhe-frontend の匿名取得）・`curl`（raw.githubusercontent.com の `LICENSE-MIT`）・`gh api`（Pages 設定の確認。新規構築では有効化も行う）・GitHub Actions デプロイのすべてがネットワーク必須。初期セットアップと FF_REV 更新時に github.com と raw.githubusercontent.com へのアクセスを要する |
| `secure-fill` | 要 | `scripts/secure_fill.py fill` はブラウザの CDP エンドポイントへ接続する（既定は loopback だけを許し、`--allow-remote-cdp` で別ホストも許す）。インターネットへの接続は依存の導入（`pip install -r scripts/requirements.txt`）だけ。既定の保管先はワークスペース外（`~/.local/share/secure-fill/vault.db`・macOS のキーチェーン / Linux の Secret Service）で、`--db` / `SECURE_FILL_DB` の指定先にも書き込む |

## 判定値の意味

| 判定値 | 意味 |
|--------|------|
| `不要` | 主要フローがネットワークを一切要さず、ワークスペース内で完結する |
| `不要（既定フローは…、任意の出力先指定でワークスペース外へ書き込み得る）` | ネットワークは不要だが、任意の出力先指定によりワークスペース外への書き込みが起こり得るため単純な「不要」と区別する |
| `一部要` | 主要フローはネットワーク不要。一部の任意ステップ・前提操作のみネットワークを要する |

## 各スキルの詳細

### create-html-report

- `scripts/render_report.py`・`scripts/validate_report.py` はいずれも Python 標準ライブラリのみで完結し、外部パッケージ導入や外部通信を行わない
- 既定の出力先は `_/reports/<report-name>.html`（ワークスペース内）
- `--output <path>` にワークスペース外を指すパス（絶対パス・`../` を含む相対パス）を指定した場合はワークスペース外へ書き込み得る。`--output` を省略するか、正規化後にワークスペース配下へ解決されるパスを指定する限り、実行結果はワークスペース内に収まる
- SKILL.md 側の詳細は [../skills/create-html-report/SKILL.md](../skills/create-html-report/SKILL.md) の「sandbox 環境での実行」節を参照

### setup-firebase-hosting

- `scripts/bootstrap-firebase.sh` は `gcloud auth login` のブラウザ認証・GCP/Firebase API 呼び出し・`gh secret set` などネットワーク越しの認証操作を必須とするため、sandbox（ネットワーク制限下）では実行できない。認証済みのローカル端末または CI 上で実行する
- `firebase.json` の作成やローカル検証（emulator 起動・`curl` での配信設定確認）はネットワーク不要なため sandbox でも実行可能
- SKILL.md 側の詳細は [../skills/setup-firebase-hosting/SKILL.md](../skills/setup-firebase-hosting/SKILL.md) の「sandbox 環境での実行について」節を参照

### create-pitch-deck

- `scripts/build_slides.py`（deck spec → 自己完結 HTML。画像の base64 埋め込みも標準ライブラリの `struct`/`base64` のみで完結）は実行時に外部通信を行わない
- `scripts/validate_slides.py` は Playwright（Chromium）でローカル HTML（`file://`）を開くのみで、ページロード時の外部通信は行わない
- ネットワークを要するのは初回セットアップの `pip install playwright` と `playwright install chromium`（ブラウザ本体ダウンロード）のみ。venv 導入済みであれば2回目以降はネットワーク不要
- 既定の出力先は `_/pitch-deck/`（ワークスペース内）。`--output` / `--brief` にワークスペース外を指すパスを指定した場合はワークスペース外へも書き込み得る
- SKILL.md 側の詳細は [../skills/create-pitch-deck/SKILL.md](../skills/create-pitch-deck/SKILL.md) の「sandbox 環境での実行」節を参照

### create-design-doc

- `scripts/capture_screenshot.py`・`scripts/check_overflow.py` は Playwright（Chromium）でローカル HTML（`file://`）を開くのみで、ページロード時の外部通信は行わない
- ネットワークを要するのは初回セットアップの `pip install playwright` と `playwright install chromium`（ブラウザ本体ダウンロード）のみ。導入済みであれば2回目以降はネットワーク不要
- 既定の出力先は `design/`（ワークスペース内）。`--output` / `--brief` にワークスペース外を指すパスを指定した場合はワークスペース外へも書き込み得る
- SKILL.md 側の詳細は [../skills/create-design-doc/SKILL.md](../skills/create-design-doc/SKILL.md) の「sandbox 環境での実行」節を参照

### actions-usage-dashboard

- `scripts/fetch_billing.py` は `gh api`（billing usage API と org のリポジトリ一覧）、`scripts/fetch_jobs.py` は `gh api`（`orgs/{org}/repos`・`repos/{o}/{r}/actions/runs`・`.../runs/{id}/jobs`・`rate_limit`）で github.com へのアクセスを必須とする。書き込み先は `--out` / `--cache` の指定先
- `scripts/summarize.py` は `--plan` を省くと `gh api orgs/<org>` を呼ぶためネットワークが必要（`--plan` 指定時は不要）。ファイルは書かない
- `scripts/build_dashboard.py` は Python 標準ライブラリのみで、ネットワークを使わない。書き込み先は `--out-dir` だけ
- Artifact / ArtifactData はツール呼び出しであり、Bash の sandbox の対象外
- ネットワークを使うコマンドだけをコマンド単位で sandbox 無効にして実行する。遮断を解除できない環境では実行できない
- 作業用ディレクトリ（rows・キャッシュ・`--out-dir`）は `mktemp -d` など作業ツリーの外に置く
- SKILL.md 側の詳細は [../skills/actions-usage-dashboard/SKILL.md](../skills/actions-usage-dashboard/SKILL.md) の「注意事項」節を参照

### setup-github-pages

- `gh repo view`（既定ブランチ解決）・`cargo install --git`（fandhe-frontend の匿名取得）・`gh api`（Pages 設定の確認。新規構築では有効化も行う）で github.com への、`curl`（`--write-third-party` 時の `LICENSE-MIT` 取得）で raw.githubusercontent.com へのネットワークアクセスが必須（raw.githubusercontent.com は #49 で加わった要件）
- `scripts/build-local.sh` と `scripts/check_site.py` はビルド・検証処理でネットワーク不要。ただし前提となる `cargo install --git` が必須なため「ネットワーク不要」とはいえず「要」と判定
- 初回セットアップ時および `FF_REV` が更新された場合に `tools/docs-site-gen/target/docs-site-install` へ docs-site をインストールする。`FF_REV` が変わらない場合のビルドはそのインストール済みバイナリを使う（`cargo install` は同一 rev の再インストールを省略する）。`--write-third-party` を付けると毎回 `LICENSE-MIT` を取得する
- GitHub Actions（`pages.yml`）による自動デプロイもネットワーク越しの push 検知と権限検証を要する
- SKILL.md 側の詳細は [../skills/setup-github-pages/SKILL.md](../skills/setup-github-pages/SKILL.md) の前提条件・ネットワーク要件を参照

### secure-fill

- `fill` は `--cdp` の CDP エンドポイント（`http://127.0.0.1:<port>` の `/json/version` と WebSocket）へ接続する。loopback への接続を遮る sandbox ではコマンド単位で sandbox を無効にする
- 依存（cryptography・websockets）の導入だけインターネットへの接続を要する。導入済みなら以後は不要
- 保管先は既定でワークスペース外（`~/.local/share/secure-fill/`）。鍵は OS の保管庫（`security` / `secret-tool`）に置くため、その操作もワークスペース外への書き込みになる
- 値の登録（`add`）とカードの `fill` は人が端末で実行する（エージェントの実行対象ではない）
- SKILL.md 側の詳細は [../skills/secure-fill/SKILL.md](../skills/secure-fill/SKILL.md) の「注意事項」節を参照

## 関連

- 判定値の正典・分担方針は移設元の `docs/sandbox-tls.md`（本リポジトリには含まれない。判定
  ラベル自体の変更管理は移設元リポジトリ側で行う）
- スキル本文の該当節は `.claude/rules/skill-authoring.md` の「sandbox 節の定型文」に従って
  記述する
