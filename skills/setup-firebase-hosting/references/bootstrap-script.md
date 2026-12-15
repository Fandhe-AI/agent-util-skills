<!-- source: skills/setup-firebase-hosting/SKILL.md のStep 1（スクリプトが行うこと・設計の理由）（SKILL.md から逐語で移した） -->
<!-- 最終確認日: 2026-12-16 -->
<!-- 取得状況: ✅ SKILL.md の記述を変更せずに移した（挙動の正は scripts/ と tests/） -->

# bootstrap-firebase.sh の詳細

SKILL.md の Step 1 から移した。`bootstrap-firebase.sh` が行う処理の 2〜4・6 と、REST API 直叩き・ロール設計の理由。1（Spark 固定・Blaze の fail-closed）と 5（鍵の発行・ローテーション・削除範囲）は承認境界・安全弁なので SKILL.md に残してある。

## スクリプトが行うこと（2〜4・6）

- **手順 2**: `firebase` / `firebasehosting` / `cloudresourcemanager` / `serviceusage` / `iam` の API を有効化
- **手順 3**: Firebase Management API で Firebase を追加。`addFirebase` が 403 の場合は必要 4 権限（`firebase.projects.update` / `resourcemanager.projects.get` / `serviceusage.services.enable` / `serviceusage.services.get`）**すべて**を `testIamPermissions` で実測し、不足があれば不足権限を列挙、すべて揃っていれば規約未承諾の可能性を案内する（決め打ちしない）。Hosting API でサイトを作成。作成が 409（already exists）の場合は自プロジェクト配下にサイトの存在を確認できたときのみ冪等成功とみなし、別プロジェクトが同じサイト ID を取得済みなら別 ID を求めて停止する
- **手順 4**: CI 用サービスアカウントを作成し**最小ロール**を付与（`roles/firebasehosting.admin` + `roles/serviceusage.apiKeysViewer`）
- **手順 6**: `gh variable set FIREBASE_PROJECT_ID` / `FIREBASE_SITE_ID`、`.firebaserc` を生成

## REST API とロールの設計

**Firebase の追加とサイト作成は firebase CLI ではなく REST API を gcloud のトークンで直接叩きます。** firebase CLI は gcloud と別の認証情報を持つため、CLI を使うとブラウザ認証がもう 1 回増えるためです。API 呼び出しには `x-goog-user-project: <PROJECT_ID>` ヘッダが必須です。gcloud のユーザー認証情報はクォータ課金先を持たず、これがないと gcloud 自身のクライアントプロジェクトが consumer とみなされて `403 SERVICE_DISABLED` になります。

付けないロールにも意味があります。Auth も Cloud Run rewrites も使わない前提なので `roles/firebaseauth.admin` / `roles/run.viewer` は付けません。その結果デプロイ時に `Unable to add channel domain to Firebase Auth` という警告が出ますが**無害**です。
