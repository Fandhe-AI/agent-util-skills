# フック回避禁止（原文）

`.claude/rules/security.md` の「フック回避禁止」節を原文のまま移した。rule 本体には要約を残している。

```bash
git commit --no-verify   # 禁止
git push --no-verify     # 禁止
```

pre-commit フックはセキュリティ・品質ゲートの役割を担うため、**いかなる理由があっても迂回しない**。フックが失敗した場合は原因を調査・修正してから再実行する（詳細は `.claude/rules/conventional-commits.md`）。
