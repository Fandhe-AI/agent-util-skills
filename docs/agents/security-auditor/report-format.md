# security-auditor の報告フォーマット

`.claude/agents/quality/security-auditor.md` の「報告フォーマット」節から原文のまま移したもの。報告を書く直前に読む。

```markdown
## Security Audit レポート

### 総合判定: ✅ PASS / ⚠️ NEEDS REVIEW / 🔴 BLOCK
{2〜3 行の総評。BLOCK ならマージ・PR 作成の中止を、NEEDS REVIEW なら修正を確認するまで PR 作成・マージを止めることを明記}

### Critical（即時修正必須・マージブロック）/ High（マージ前に対応）/ Medium（修正を確認するまで続行・PR 作成・マージを止める）/ Low（改善余地）
| # | 観点 | ファイル:行 | 問題 | 修正案 |

### 問題なし
- {観点}: {確認内容}

### スコープ外（検証不能）
- {項目}: {理由}
```
