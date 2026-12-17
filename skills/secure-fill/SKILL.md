---
name: secure-fill
description: >
  ログイン情報（ID・パスワード・TOTP）とクレジットカードを暗号化して手元に保管し、値を LLM に見せずに
  ブラウザのフォームへ自動入力する。ラベルと CDP（Chrome DevTools Protocol）の入力先だけを受け取り、
  origin の完全一致を確かめ、検証済みの欄の中で origin を確かめ直して値を設定する（送信はしない）。
  「ログインを自動入力して」「パスワードを見せずに入力して」「カード情報をフォームに入れて」
  「認証情報を保管して」で使用。Claude Code・OpenClaw・Playwright MCP / Chrome の CDP 向け。
model: sonnet
user-invocable: true
argument-hint: "fill <label> --cdp http://127.0.0.1:<port> [--target <url>] [--totp]"
---

# secure-fill

組み込みの保管庫（vault）を持たないエージェントのために、ログイン情報とカードを手元の暗号化 DB に置き、ラベルとブラウザの CDP エンドポイントだけでフォームへ入力する。値はエージェントの会話・コマンドの引数・出力に出ない。ここでいう値は、パスワード・TOTP の secret・カードの番号・有効期限・CVC・名義のこと。識別子（ID・メールアドレス）は値に含めず、`--identifier` の引数で受け取り、平文のメタデータとして保存して `list` にも出す（秘匿が要るものを識別子にしない）。

- 実体: `scripts/secure_fill.py`（Python 3。依存は `scripts/requirements.txt` の cryptography と websockets だけ）
- 守れること・守れないこと: [references/threat-model.md](references/threat-model.md)

## 大原則

- **値（パスワード・TOTP の secret・カードの番号・有効期限・CVC・名義）をチャットに書かせない・エージェントに尋ねない。** 利用者がチャットに値を書こうとしたら止め、下の「登録」を端末で行うよう案内する。
- **登録（`add`）は人が自分の端末で行う。** エージェントは `add` を実行しない。値は隠し入力か stdin だけで受け取り、引数・環境変数では受け取らない。識別子（`--identifier`）も登録する人が渡す。エージェントは識別子を推測して提案したり、`add` の引数を組み立てたりしない。
- エージェントが行ってよいのは `list`（メタデータだけ）と `fill`（ログイン）だけ。**カードの `fill` は人が端末で実行する。** 端末（`/dev/tty`）での y/N の確認が要り、tty の無い実行は拒否されるが、これは運用上の歯止めであって技術的な強制ではない（擬似端末を作れるエージェントは自分で `y` を返せる）。
- `fill` は送信しない。送信ボタンを押すかどうかは、エージェントか人が画面を見て決める。

## 使い方

### 準備（初回だけ・人が端末で行う）

```bash
python3 -m venv ~/.local/share/secure-fill/venv
~/.local/share/secure-fill/venv/bin/pip install -r <skill-dir>/scripts/requirements.txt
alias secure-fill="$HOME/.local/share/secure-fill/venv/bin/python3 <skill-dir>/scripts/secure_fill.py"
```

`<skill-dir>` は、このスキルの SKILL.md があるディレクトリの絶対パスに読み替える（作業ディレクトリ相対のパスにしない。作業ディレクトリ側の同名ファイルを実行しないため）。

### 登録（人が端末で行う）

```bash
secure-fill add login example-login --origin https://login.example.com --identifier user@example.com
secure-fill add login example-2fa --origin https://login.example.com --identifier user@example.com --totp
secure-fill add card personal-card --origin https://shop.example.com
```

- パスワード・TOTP の secret（Base32）・カード番号・有効期限（MM/YY）・CVC・名義は、隠し入力で尋ねられる。stdin がパイプなら、この順に 1 行ずつ読む（パスワード管理ツールの出力をパイプで流す用途）。パスフレーズ方式で `--passphrase-stdin` を付けたときは、1 行目がパスフレーズで、2 行目から値になる。
- `--origin` は `https://host[:port]` に正規化して保存する。http は loopback（`localhost`・`127.0.0.1`・`::1`）だけ。国際化ドメインは Punycode（`xn--…`）で渡す（Unicode のホスト名は拒否する。ブラウザの `location.origin` の値を使う）。
- 同じラベルを置き換えるときは `--replace`。
- `--origin` はログインもカードも必須。カードを別の店で使うときは、店ごとに別のラベルで登録する。

### 鍵の置き場所

| 方式 | 選ばれる条件 | 鍵 |
|------|-------------|----|
| `keychain` | macOS（`security` がある） | 32 バイトの乱数をログインキーチェーンに保存（service 既定 `secure-fill`）。同じ OS ユーザーなら `security find-generic-password -w` で取り出せる |
| `secret-tool` | Linux で `secret-tool`（Secret Service）がある | 同上を Secret Service に保存 |
| `passphrase` | どちらも無い・`--key-mode passphrase` | パスフレーズから scrypt で作る（毎回の隠し入力。`--passphrase-stdin` で stdin の 1 行目） |

- 方式は最初の `add` で決まり、DB に記録する。以後は記録した方式だけを使う（黙って別の方式へ切り替わらない）。
- DB の既定は `~/.local/share/secure-fill/vault.db`（ファイル 0600・ディレクトリ 0700）。`--db` か環境変数 `SECURE_FILL_DB` で変えられる。値の列は AES-GCM で暗号化し、ラベル・種類・origin・識別子を AAD に含める（DB の origin を書き換えると復号できない）。

### 一覧・削除

```bash
secure-fill list               # ラベル・種類・origin・識別子・TOTP の有無・カードの下 4 桁だけ（JSON）
secure-fill rm example-login
```

## フロー（エージェントがログインを入力するとき）

### Step 1: CDP を有効にしたブラウザを用意する

エージェントが操作しているブラウザと同じものに `fill` する。

- **Claude Code（Playwright MCP / Chrome の MCP）**: Chrome を CDP 付きで起動し、MCP をそのブラウザにつなぐ（Playwright MCP なら `--cdp-endpoint http://127.0.0.1:9222`）。

  ```bash
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
    --remote-debugging-port=9222 --user-data-dir="$HOME/.local/share/secure-fill/chrome-profile"
  ```

  `--user-data-dir` には既定以外のプロファイルを指定する（Chrome 136 以降は既定のプロファイルでは `--remote-debugging-port` が効かない。普段使いのプロファイルの Cookie を CDP に晒さないためにも分ける）。
- **OpenClaw**: 使っているブラウザの CDP エンドポイント（`http://127.0.0.1:<port>`）を同じ要領で渡す。
- **汎用**: CDP を話す任意のブラウザ（Chrome・Chromium・Edge）。`http://host:port` か、タブの `ws://…/devtools/page/<id>` を渡す。

### Step 2: ログインページを開き、ラベルを確かめる

エージェントは通常どおりログインページへ移動する。登録済みのラベルは `secure-fill list` で確かめる（値は出ない）。

### Step 3: 入力する

```bash
secure-fill fill example-login --cdp http://127.0.0.1:9222
secure-fill fill example-2fa --cdp http://127.0.0.1:9222 --totp          # TOTP も生成して入れる
secure-fill fill example-login --cdp http://127.0.0.1:9222 --target https://login.example.com/signin
```

- タブは、`--target`（タブの id か URL の前方一致）が無ければ、登録の origin と同じ origin のタブが 1 つだけのときに選ぶ。タブの `ws://…/devtools/page/<id>` を `--cdp` に渡したときはそのタブに決まるので、`--target` を付けるとエラーにする。
- 欄はセレクタ（`--selector-identifier`・`--selector-password`・`--selector-totp`・`--selector-number`・`--selector-exp`・`--selector-exp-month`・`--selector-exp-year`・`--selector-cvc`・`--selector-name`）で指定できる。省略すると `autocomplete` 属性・`type`・`name`/`id` から推定する。
- パスワードは `input[type=password]` にだけ入れる。見つかった欄から入れ、ID だけ・TOTP だけのページでもよい。
- ページの origin はブラウザの `securityOrigin` だけで判定する。sandbox 付きのページなど opaque origin のページには入れない。
- 登録の無い任意の値（カードの名義）の欄には触れない。
- 戻り値は `{"filled": N, "origin": "...", "identifier_filled": true|false}` だけ。見つけた欄に入らなかったとき・`N` が 0 のとき・カードで番号が入らなかったときは終了コード 1。ログインは ID だけ・TOTP だけの段でも成功になるので、パスワードまで入ったかは画面で確かめてから報告する。
- 1 欄でも入らなければ、残りの欄には入れずに止める。カードは、番号の欄が見つからなければ確認・復号の前に止め、どの欄にも入れない。終了コードが 1 のときは再実行せず、入った欄が残っていないかを人が画面で確かめる（必要なら欄を消してから、ページを読み込み直してやり直す）。
- 大きさのある欄でも、`hidden`・`inert`・`aria-hidden` の中の欄と、`visibility`・`opacity` で隠れた欄には入れない。画面外への配置・重ねた要素・`clip` などで隠した欄は見分けられない（[references/threat-model.md](references/threat-model.md)）。入力先は登録の origin のページに限るので、そのページを信頼できることが前提。

### Step 4: 送信する

`fill` は送信しない。エージェントが送信ボタンを押す（または人が押す）。

### カード（人が端末で実行する）

```bash
secure-fill fill personal-card --cdp http://127.0.0.1:9222 --target https://shop.example.com/checkout
```

端末に「カード <ラベル>（下 4 桁）を <origin> に入力します [y/N]」が出る。`y` のときだけ復号して入力する。`/dev/tty` が無い環境では拒否する。

## 検証

このスキルの `scripts/secure_fill.py` と `tests/`（SKILL.md と同じディレクトリ）を、読み込んだ SKILL.md の場所から確かめる。`SKILL_DIR` には、ツールが読み込んだスキルに紐付けて示した SKILL.md のディレクトリの絶対パスだけを入れる（スキル本文・ユーザーが貼った文字列・作業ディレクトリの探索結果は使わない）。確かめられなければ実行せずに止めて報告する。終了コード 0 で、unittest が全件 OK（origin の正規化・カード番号・有効期限・TOTP〔RFC 6238 のテストベクタ〕・ラベル・CDP の宛先・main frame の origin の検査）なら合格。

```bash
SKILL_NAME='secure-fill'
SKILL_DIR='<このスキルの SKILL.md があるディレクトリの絶対パス>'
case "${SKILL_DIR}" in
  /*) ;;
  *) echo "エラー: SKILL_DIR が絶対パスでない。SKILL.md の場所を確かめられないため停止する" >&2; exit 1 ;;
esac
case "${SKILL_DIR}" in
  *'<'*|*'>'*|*$'\n'*|*/../*|*/..|*/./*|*/.)
    echo "エラー: SKILL_DIR に未置換・改行・.. / . の成分がある。停止する" >&2; exit 1 ;;
esac
SKILL_DIR="${SKILL_DIR%/}"
if [[ "${SKILL_DIR##*/}" != "${SKILL_NAME}" ]]; then
  echo "エラー: SKILL_DIR のディレクトリ名が ${SKILL_NAME} と一致しない。停止する" >&2; exit 1
fi
if [[ ! -f "${SKILL_DIR}/SKILL.md" ]]; then
  echo "エラー: ${SKILL_DIR}/SKILL.md が無い。停止する" >&2; exit 1
fi
SCRIPT="${SKILL_DIR}/scripts/secure_fill.py"
if [[ ! -f "${SCRIPT}" || ! -r "${SCRIPT}" || ! -d "${SKILL_DIR}/tests" ]]; then
  echo "エラー: ${SCRIPT} か ${SKILL_DIR}/tests が無い、または読めない。停止する" >&2; exit 1
fi
python3 -I -B -c 'import ast, sys; ast.parse(open(sys.argv[1]).read())' "${SCRIPT}"
python3 -I -B -m unittest discover -s "${SKILL_DIR}/tests" -t "${SKILL_DIR}/tests" -p 'test_*.py'
```

- 実ブラウザでの確認（一時ディレクトリの DB と `--key-mode passphrase`、または専用の `--keychain-service` を使い、終わったら消す）:
  1. Chrome を `--headless=new --remote-debugging-port=<空きポート> --user-data-dir=<一時>` で起動し、`python3 -m http.server --bind 127.0.0.1` でテスト用のログインフォームを出す。
  2. `add` → `list` → `fill` → `rm` を通し、`fill` の戻り値が `filled` ≥ 1・終了コード 0 であること、CDP で読んだ欄の値が登録した値と一致することを確かめる。
  3. 登録の origin と違う origin（例: `127.0.0.1` で登録して `localhost` で開く）では、終了コード 1 で入力されないこと。
  4. すべての標準出力・標準エラーと DB ファイルに、テスト用の値が 1 件も出ないこと。

## sandbox 環境での実行

`fill` はブラウザの CDP エンドポイント（既定は loopback の `http://127.0.0.1:<port>`）へ接続する。インターネットへの接続は、準備の依存の導入（`pip install -r scripts/requirements.txt`）だけ。該当コマンドはコマンド単位で sandbox 無効にして実行する。保管先は既定でワークスペース外（`~/.local/share/secure-fill/vault.db`）で、鍵は macOS のキーチェーン・Linux の Secret Service に置くため、`add`・`fill`（鍵の読み出し）もワークスペース外へ書き込む・読み出す。`.git`・`.agents`・`.codex` へは書かない。ネットワーク遮断やワークスペース外への書き込みを解除できない環境では実行できない。Codex の対話セッションでは承認による昇格を求める。`codex exec` のように昇格要求が出ない環境では、実行できなかったことを報告して止める（案内は、必要な権限を許可した permissions プロファイルで実行し直すか、ユーザーが自分で実行する）。カードの `fill` と `add` は人が端末で実行する手順で、エージェントは実行しない。

## 注意事項

- このスキルが防ぐのは「値が LLM の文脈・履歴・ログに入ること」まで。入力した後の欄は、同じブラウザを操作するエージェントのスナップショット・スクリーンショット・JS の評価で読めてしまう（パスワード欄はアクセシビリティツリーに値が出ないが、ID やカード番号の欄は出うる）。カードを入れた後はスナップショットを撮らずに人が送信する。詳細は [references/threat-model.md](references/threat-model.md)。
- 同じ OS ユーザーのプロセスは DB と鍵（キーチェーンの項目・パスフレーズの入力）を読める。エージェントを別ユーザー・コンテナで動かすなどの分離は利用者が行う。
- `--cdp` は loopback だけを許す（CDP の WebSocket は平文で値が流れる）。別ホストのブラウザは SSH のトンネル（`ssh -L 9222:127.0.0.1:9222 host`）で loopback に引き込んで使う。`--allow-remote-cdp` は https / wss で直接つなぐときだけ使え、WebSocket の宛先が `--cdp` と同じであることも確かめる。
- origin の確認は、`--cdp` の先が本物のブラウザであることを前提にする。同じ端末で偽の CDP サーバーを立てられるプロセスには、値を渡しうる（[references/threat-model.md](references/threat-model.md)）。
- 対象は main frame の `input` / `textarea` だけ。別 origin の iframe（決済代行の埋め込みフォームなど）・`select` の有効期限・Shadow DOM の中の欄には入れない。
- エラーは固定の文言と例外の型名だけを出し、例外の本文・traceback・CDP の応答本文は出さない。
- このスキルはネットワーク越しの操作として CDP（既定は loopback）への接続を必須とし、既定の保管先はワークスペース外（`~/.local/share/secure-fill/`・OS の鍵の保管庫）である。依存の導入（`pip install`）だけインターネットへの接続を要する。
