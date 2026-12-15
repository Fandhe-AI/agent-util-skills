<!-- source: skills/setup-firebase-hosting/SKILL.md のStep 2・3・4（ベース URL の環境変数化・firebase.json・curl 確認）（SKILL.md から逐語で移した） -->
<!-- 最終確認日: 2026-12-16 -->
<!-- 取得状況: ✅ SKILL.md の記述を変更せずに移した（挙動の正は scripts/ と tests/） -->

# サイト設定の詳細（ベース URL・firebase.json・配信確認）

SKILL.md の Step 2・3・4 から移した。

## Step 2: ベース URL の例（Rust）

Rust の例:

```rust
pub const BASE_URL: &str = match option_env!("SITE_BASE_URL") {
    Some(url) => url,
    None => "https://<site-id>.web.app",
};
```

```rust
// build.rs — これがないと target/ を再利用する self-hosted ランナーで
// 「環境変数を変えたのに古い canonical が出力され続ける」状態になる
fn main() {
    println!("cargo:rerun-if-env-changed=SITE_BASE_URL");
}
```

## Step 3: firebase.json

```json
{
  "hosting": {
    "site": "<site-id>",
    "public": "dist",
    "trailingSlash": false,
    "cleanUrls": false,
    "ignore": ["firebase.json", "**/.*"],
    "headers": [
      {
        "source": "**",
        "headers": [{ "key": "Cache-Control", "value": "public, max-age=3600" }]
      },
      {
        "source": "/sw.js",
        "headers": [{ "key": "Cache-Control", "value": "no-cache" }]
      },
      {
        "source": "/static/**",
        "headers": [
          { "key": "Cache-Control", "value": "public, max-age=0, must-revalidate" }
        ]
      }
    ]
  },
  "emulators": {
    "hosting": { "port": 5002 },
    "singleProjectMode": true
  }
}
```

守るべき点:

- **`trailingSlash: false`** — canonical を末尾スラッシュなしで出しているなら必須。既定は `/about/` に正規化するため、放置すると全ページで canonical と実 URL が 301 1 回分ずれます。逆に canonical が末尾スラッシュありなら指定不要です
- **`headers` は後方のエントリが勝ちます。** catch-all `**` を先頭に置き、個別指定を後ろに並べます。また **HTML ページのリクエストパスは拡張子なし**（`/about`）なので `**/*.html` ではマッチしません。catch-all で拾ってください
- **ファイル名にコンテンツハッシュがないアセットに `immutable` を付けない。** 更新が永久に届かなくなります。`max-age=0, must-revalidate` なら 304 で済み転送量もほぼ消費しません
- **Service Worker を使うなら `/sw.js` は `no-cache`。** SW スクリプト本体がキャッシュされるとキャッシュ世代管理が機能せず、利用者が古いビルドに固定されます
- **`trailingSlash: false` の既知の無限リダイレクト**（[superstatic#235](https://github.com/firebase/superstatic/issues/235)）— `X.html` と `X/index.html` が共存すると発生します。出力に衝突がないか確認してください
- macOS では 5000 番を ControlCenter（AirPlay Receiver）が占有するため、エミュレータのポートを変えておきます

## Step 4: curl で確認する項目

emulator を起動したあと（SKILL.md の Step 4 のフェンス）に実行する。

`curl` で確認する項目:

```bash
B=http://127.0.0.1:5002
curl -s -o /dev/null -w '%{http_code}\n' "$B/about"            # 200（リダイレクトなし）
curl -s -o /dev/null -w '%{http_code} %{redirect_url}\n' "$B/about/"  # 301 → /about
curl -sI "$B/sw.js" | grep -i cache-control                     # no-cache
# .wasm は URL にグロブを使えないため、出力ディレクトリから実在する成果物のパスを特定して確認する
# 例: wasm_file="$(find <出力ディレクトリ> -name '*.wasm' -print -quit)" → そのパスを URL に変換して確認
curl -s -o /dev/null -w '%{content_type}\n' "$B/<実在する成果物のパス>.wasm"  # application/wasm
curl -s -o /dev/null -w '%{http_code} redirects=%{num_redirects}\n' -L "$B/about/"  # 無限リダイレクトがないこと
```
