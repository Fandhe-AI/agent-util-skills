# 手順 B: classic branch protection を別枠で掃く（原文）

`.claude/rules/ruleset-policy.md` の「手順 B」を原文のまま移した。

`.claude/rules/ruleset-policy.md` は classic の `strict` も対象と明記しているが、`/rulesets`
系エンドポイントは classic の設定を返さない。既定ブランチを解決し、存在確認は**終了コードでは
なく HTTP status** で行う（`gh api` はエラーも stdout に出す仕様のため、`>/dev/null 2>&1` の
成否だけでは 403（権限不足）と 404（未保護）を区別できない）。

```bash
repo="Fandhe-AI/<REPO>"

db=$(gh repo view "${repo}" --json defaultBranchRef --jq '.defaultBranchRef.name')   # main 決め打ち禁止
db_enc=$(printf '%s' "${db}" | jq -sRr '@uri')                                        # release/1.0 等の / を保護
code=$(gh api -i "repos/${repo}/branches/${db_enc}/protection" 2>/dev/null | awk 'NR==1{print $2}')
case "${code}" in
  200) gh api "repos/${repo}/branches/${db_enc}/protection" --jq '{
         strict: (if .required_status_checks == null then "none" else .required_status_checks.strict end),
         enforce_admins: .enforce_admins.enabled,
         unbound: [.required_status_checks.checks[]? | select(.app_id == null) | .context]
       }' ;;                                   # classic は integration_id ではなく app_id
  404) echo "classic BP なし（${db}）" ;;
  *)   echo "判定不能 (HTTP ${code:-?}) — Administration: read 権限を確認。green と扱わない" ;;
esac
```

`branches/{branch}/protection` の呼び出しには Administration: read 権限が必要。

実行例（`Fandhe-AI/agent-cli-skills` は ruleset 運用のため 404 経路を実測。200 経路は
GitHub REST のスキーマ通りの合成 JSON で jq の抽出式のみ検証済み — 本リポジトリ配下に
classic BP を持つサンプルが見つからず、未検証の抽出式をそのまま載せないため）:

```
$ bash sweep_b.sh Fandhe-AI/agent-cli-skills
classic BP なし（main）

$ echo '{"required_status_checks":{"strict":true,"checks":[{"context":"ci","app_id":123},{"context":"legacy","app_id":null}]},"enforce_admins":{"enabled":true}}' \
  | jq '{strict:(if .required_status_checks == null then "none" else .required_status_checks.strict end), enforce_admins:.enforce_admins.enabled, unbound:[.required_status_checks.checks[]? | select(.app_id==null) | .context]}'
{"strict":true,"enforce_admins":true,"unbound":["legacy"]}
```

注記: 抽出式は当初 `.required_status_checks.strict // "none"` だったが、jq の `//` は
`false` も「値なし」と同様に右辺へ置換するため、strict が明示的に `false` の classic BP を
`"none"`（未設定）と誤報告するバグがあった。上の `if ... == null then "none" else ... end`
形へ修正済み。合成 JSON の実行例は `strict: true` の入力であり、新旧どちらの式でも出力は
同一のため、上の出力記録はそのまま有効である。
