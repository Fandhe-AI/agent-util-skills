<!-- source: skills/setup-firebase-hosting/SKILL.md のよくある失敗と原因（SKILL.md から逐語で移した） -->
<!-- 最終確認日: 2026-12-16 -->
<!-- 取得状況: ✅ SKILL.md の記述を変更せずに移した（挙動の正は scripts/ と tests/） -->

# よくある失敗と原因

SKILL.md の「よくある失敗と原因」から移した表。bootstrap・CI・配信で失敗したときに開く。

| 症状 | 原因 |
|------|------|
| `addFirebase` が `403 The caller does not have permission` | Firebase 利用規約が未承諾（IAM 不足と同じ文言。`testIamPermissions` で切り分け） |
| `403 SERVICE_DISABLED` / `requires a quota project` | API 呼び出しに `x-goog-user-project` ヘッダがない |
| デプロイ step が `403 Resource not accessible by integration` | `permissions` に `checks: write` がない |
| CI だけ `command not found`（ローカルは通る） | self-hosted ランナーの PATH に `~/.cargo/bin` がない |
| CI は緑なのにサイトが更新されない | デプロイ step がスキップされている（変数未設定を fail にしていない） |
| canonical と実 URL が 301 ずれる | `trailingSlash` の設定が canonical の形式と食い違っている |
| 更新したのに古い JS/CSS/wasm が配信され続ける | コンテンツハッシュのないファイル名に `immutable` を付けている |
| デプロイ時に `Unable to add channel domain to Firebase Auth` | Auth 用ロールを付けていないため。Auth を使わないなら無害 |
