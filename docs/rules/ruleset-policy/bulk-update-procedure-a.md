# 手順 A: 全 branch ruleset のスイープ（原文）

`.claude/rules/ruleset-policy.md` の「手順 A」を原文のまま移した。コマンド・実行例・effective rules でのクロスチェックを含む。

**PUT した ruleset 単体だけを見ない。** 同じブランチに複数の ruleset が併存し得るため
（実例: `fandhe-backend` は `main-protection` と `main-required-checks` の 2 ruleset が
同一ブランチに適用されている）、`GET /repos/{o}/{r}/rulesets` で branch target の全 ruleset を
まず列挙してから 1 件ずつ詳細を掃く。org 継承 ruleset（`source_type == "Organization"`）を
repo 側エンドポイントで引くと 404 になり「未束縛 0 件 = clean」と誤読するため、
`source_type` でエンドポイントをルーティングする。

```bash
repo="Fandhe-AI/<REPO>"
org="${repo%%/*}"

gh api "repos/${repo}/rulesets" \
  --jq '.[] | select(.target == "branch") | [(.id|tostring), .name, (.source_type // "unknown")] | @tsv' |
while IFS=$'\t' read -r id name src; do
  case "${src}" in
    Repository)   path="repos/${repo}/rulesets/${id}" ;;
    Organization) path="orgs/${org}/rulesets/${id}" ;;   # repo 側で引くと 404 → 誤って clean に見える
    *)            echo "UNKNOWN source_type: ${name} (${src}) — 手動確認"; continue ;;
  esac
  gh api "${path}" --jq '{
    name: .name,
    enforcement: .enforcement,
    bypass: (.bypass_actors | length),
    strict: ([.rules[]? | select(.type=="required_status_checks")
              | .parameters.strict_required_status_checks_policy] | first),
    total:   ([.rules[]? | select(.type=="required_status_checks")
              | .parameters.required_status_checks[]?] | length),
    unbound: [.rules[]? | select(.type=="required_status_checks")
              | .parameters.required_status_checks[]?
              | select(.integration_id == null) | .context]
  }'
done
```

実行例（`Fandhe-AI/agent-cli-skills` で実測。`while` ループはインライン実行不可の環境があるため
1 ファイルにしてから `bash` で実行した）:

```
$ bash sweep_a.sh Fandhe-AI/agent-cli-skills
{"bypass":0,"enforcement":"active","name":"main-protection","strict":false,"total":10,"unbound":[]}
```

2 ruleset が併存する `fandhe-backend` でも実測済み（列挙 → ルーティングが両エントリを掃く証拠）:

```
$ bash sweep_a.sh Fandhe-AI/fandhe-backend
{"bypass":0,"enforcement":"active","name":"main-protection","strict":false,"total":18,"unbound":[]}
{"bypass":0,"enforcement":"active","name":"main-required-checks","strict":false,"total":1,"unbound":[]}
```

`unbound` が空配列でも `total == 0` なら「未束縛 0 件」ではなく required check 未設定
（「strict 以外の必須構成」表の失格状態）である。`total` と `unbound` を必ず併記し、
`join(",")` で空配列にして両者を混同しない。

参考: `GET /repos/{o}/{r}/rules/branches/{branch}`（effective rules。ブランチ名は `@uri` で
エンコードする。`automerge-design.md` の G4/G6 が同エンドポイントで `integration_id` を検証
済み）は org 継承分もマージ済みの `required_status_checks` を単一呼び出しで返し、上記スイープの
`total`/`unbound` のクロスチェックに使える（実測: `agent-cli-skills` で `integration_id` 付き
10 件を確認）。ただし `bypass_actors` と `enforcement` は ruleset 単位のメタデータであり
effective rules には含まれないため、この節の主目的（bypass 軸の検証）では手順 A の per-ruleset
スイープが引き続き必須である。
