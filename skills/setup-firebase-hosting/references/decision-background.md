<!-- source: skills/setup-firebase-hosting/SKILL.md のプランの根拠・他サービス・鍵管理の方針（SKILL.md から逐語で移した） -->
<!-- 最終確認日: 2026-12-16 -->
<!-- 取得状況: ✅ SKILL.md の記述を変更せずに移した（挙動の正は scripts/ と tests/） -->

# 判断の背景（Blaze・他サービス・鍵管理）

SKILL.md から移した。ユーザーに「なぜ Spark か」「なぜ他の GCP サービスでないか」「鍵管理をどうするか」を説明するときに開く。

## Blaze に上限を強制する手段が無い理由

SKILL.md の「2. プラン（Spark / Blaze）」で「Blaze には上限を強制する手段がありません」とした根拠。

1. 予算アラートは止めない — 公式に *"budgets and budget alerts do **not** cap your usage or charges"*
2. Cloud Spend Caps（ハードキャップ）は Gemini API / Gemini Enterprise Agent Platform / Cloud Run / Cloud Run functions のみ対応で、**Firebase Hosting は対象外**
3. 予算通知 → Pub/Sub → Cloud Functions で請求無効化する定番の回避策は、無効化すると Spark 相当に戻る = **結局サイトが停止**し、検知ラグ分は課金される

悪意ある大量アクセス（denial of wallet）でも被害は非対称です。Spark は金銭被害 0 円で「その月止まる」に限定（損害上限が確定）、Blaze は課金が続くうえサイトは止まらず攻撃者に配信し続けます。

## 他の GCP サービスを選ばない理由

日本向けサービスの場合、いずれも**コストではなく地理的制約**で不適合です。

| サービス | 不適合の理由 |
|---------|-------------|
| Cloud Storage 静的ホスティング | 無料枠が `us-east1` / `us-west1` / `us-central1` 限定。HTTPS には Cloud Load Balancing（月 $18 前後）が必須で無料にならない |
| Cloud Run | 無料の下り転送が**北米からの 1 GB/月のみ**。東京リージョン配信は 1 リクエスト目から課金対象 |
| App Engine スタンダード | 下り転送が **1 GB/日**で Firebase Hosting より厳しく、静的配信にインスタンス時間を消費する |

## 鍵管理の将来方針

鍵ベース認証（本スクリプトの発行記録方式）は削除根拠を GCP 側に限定する設計だが、鍵そのものの発行・失効・ローテーションという運用コストは残る。Workload Identity Federation（OIDC）へ移行すれば長期有効な鍵を発行しない構成にできるため、鍵管理の必要性自体を解消する根本解決になる。本スキルは構成の単純さを優先して鍵 + 発行記録方式を採るが、長期運用では WIF 移行を検討する。
