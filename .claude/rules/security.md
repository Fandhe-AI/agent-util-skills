---
description: スキル・Agent のセキュリティチェックリスト。OWASP Top 10・ハードコード秘密情報・コマンドインジェクション等を定義し、問題発見時はマージ/PR をブロックする。security-auditor Agent が本ファイルを基準とする。
applies_to: create-pr, implement-issue, implement-review, implement-review-pr, security-auditor
---

# セキュリティチェックリスト

原文・長い例・検出コマンドは `docs/rules/security/`（`owasp-table`・`secret-detection`・`command-injection-examples`・`ssrf-denylist`・`hook-bypass`）。

## OWASP Top 10 観点

A01 `gh` / `git` の認証・権限スコープ／A02 トークン・パスワードの平文ログ・コミット／A03 シェルへの外部入力のクォート・エスケープ／A04 最小権限（Agent の tools リスト等）／A05 デフォルト認証情報・デバッグ出力の残留／A06 外部スクリプトの無検証実行／A07 `gh auth` の状態確認・トークン期限／A08 スクリプト・設定ファイルの改ざん検知／A09 エラー・失敗の報告／A10 SSRF（`WebFetch` のドメイン制限・外部 URL の検証）。確認文の原文は `owasp-table.md`。

## ハードコード秘密情報

チェック対象:

- `.env`・`.env.local`・`*.env` ファイルのコミット混入
- `GITHUB_TOKEN`・`GH_TOKEN`・API キーの直書き
- パスワード・秘密鍵の変数への代入（`password=`・`secret=`・`token=` 等）
- 認証情報を埋め込んだ接続文字列（`scheme://user:pass@host`）・JWT
- 構造化ファイル（`config.yml`・`settings.json`・`*.tf`・k8s manifest 等）に直接書かれた実値

検出は `create-commit` Step 2 と同じ ERE で、**追加行だけ**を対象にする（必ず `grep -E`）。**マッチ行は出力せず `grep -c` の件数と終了コードだけで判定する**（検出器が漏洩経路になるため）。**grep の終了コード 2 以上は「検出なし」ではなく検査失敗として中止する（fail-closed。`|| true` や `${hits:-0}` で倒さない）。** 検出側・除外側の双方を既知サンプルで自己テストしてから本検査を走らせ（期待値は件数と終了コード。構文エラーサンプルが「検査失敗」へ倒れることも確認する）。コマンド全文・自己テストの手順は `secret-detection.md`、実装は `skills/create-commit/SKILL.md` Step 2 (a)。

**パターン照合は網羅的な検出ではない**（任意の変数名への代入・規則性の無い自社発行トークン・除外パターンに偶然一致する実値は拾えない）。**何も検出しなくても、staged 差分の追加行を秘密情報の観点で目視レビューする**（`skills/create-commit/SKILL.md` Step 2 (b)）。GitHub の secret scanning / push protection は push 時点の追加の防御線で、この手順の代替にならない。

発見した場合は**コミット・PR 作成を中止**し、ユーザーに警告する。

## コマンドインジェクション

`gh`・`git`・シェルコマンドへ外部入力を渡すときは、変数を `"${var}"` でクォートし、ユーザー入力をそのままコマンドに展開しない。シングルクォートを含む文字列は HEREDOC（`<<'EOF'`）で渡す。クォート済み展開はコマンドインジェクションにならないが、信頼できない内容の妥当性検証は別途必要。悪い例・良い例は `command-injection-examples.md`。

## SSRF（Server-Side Request Forgery）

`WebFetch` では許可ドメインを明示し（例: `github.com`・`docs.github.com`）、ユーザー入力の URL をそのまま渡さない。内部・特殊用途アドレス（RFC 1918・loopback・link-local・IPv6 ULA・クラウドメタデータ）へのアクセスを禁止し、この拒否は**名前解決後の IP とリダイレクト先の URL** にも同じ基準で適用する（DNS リバインディング・リダイレクト経由の迂回を防ぐ）。アドレスの一覧は `ssrf-denylist.md`。

## フック回避禁止

`git commit --no-verify`・`git push --no-verify` は**いかなる理由でも迂回しない**（pre-commit フックはセキュリティ・品質ゲート）。フックが失敗した場合は原因を調査・修正してから再実行する（詳細は `./conventional-commits.md`）。

## 問題発見時のアクション

| 重大度 | アクション |
|--------|-----------|
| 高（秘密情報露出・インジェクション） | 処理を即座に中止。ユーザーに警告して修正を要求 |
| 中（設定ミス・権限過剰） | ユーザーに警告。修正確認後に再試行 |
| 低（ログ不足・改善提案） | レポートに記載して続行 |

セキュリティ問題が**未解決**の場合、PR 作成・マージをブロックする。
