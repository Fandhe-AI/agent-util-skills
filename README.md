# Agent Util Skills

Claude Code・Codex・OpenCode・Hermes Agent・Gemini CLI・Muse Code で使えるユーティリティスキル集。`create-html-report`（自己完結 HTML レポート生成）と `setup-firebase-hosting`（Firebase Hosting 公開環境構築）の 2 スキルを、開発ワークフロースキル集 [Fandhe-AI/agent-cli-skills](https://github.com/Fandhe-AI/agent-cli-skills) から本リポジトリへ移設して独立管理する。加えて `create-pitch-deck`（企画提案スライド生成）、`create-design-doc`（UI/UX 設計資料生成）、`setup-github-pages`（GitHub Pages ドキュメントサイト構築・更新）、`actions-usage-dashboard`（org の Actions 利用分数を日次集計し Dashboard 型 Artifact で可視化）、`secure-fill`（ログイン情報・カードを暗号化して保管し、値を LLM に見せずに CDP でフォームへ入力）を本リポジトリで新規開発し、合わせて 7 スキルを上流ソースとして管理する。

インストールには [vercel-labs/skills](https://github.com/vercel-labs/skills) CLI を使用する。

## 使い方 — スキルの追加

```bash
# スキル一覧を表示
npx skills add Fandhe-AI/agent-util-skills --list

# 特定のスキルを追加（例: create-html-report。Codex・OpenCode などの .agents/skills へ）
npx skills add Fandhe-AI/agent-util-skills --skill create-html-report -a codex -y

# 複数のスキルを追加
npx skills add Fandhe-AI/agent-util-skills --skill create-html-report --skill setup-firebase-hosting -a codex -y

# 全スキルを追加（`--all` は全エージェントへ入れるので、`-a` で指定するなら `--skill '*'` を使う）
npx skills add Fandhe-AI/agent-util-skills --skill '*' -a codex -y
```

Claude Code へは `-a claude-code` を指定する（`.claude/skills/` に追加される）。`--copy` でファイルコピー、`-g` でグローバルにインストールできる。ツールごとの配置・起動・引数・承認の違いは次節を参照。

## Claude Code・Codex・OpenCode・Hermes Agent・Gemini CLI・Muse Code での使い方

スキルは 6 ツール（Claude Code・Codex・OpenCode・Hermes Agent・Gemini CLI・Muse Code）のどれで読んでも同じ手順で動くように書く（規約は [tool-neutral-skills.md](./.claude/rules/tool-neutral-skills.md)、静的検査は `.github/scripts/check-tool-neutral.sh --strict` で CI の Skill structure check が実行する）。違うのは配置場所・起動の仕方・引数の渡し方・承認の書き方だけである（`actions-usage-dashboard` のように、出力先が claude.ai の Artifact であるスキルは、その公開の Step が Claude の Artifact に依存する）。ただし同梱スクリプトを使うスキルは、読み込んだ SKILL.md があるディレクトリ（SKILL.md ファイル自体ではなくその親ディレクトリ）の絶対パス（`SKILL_DIR`）を、ツールが読み込んだスキルに紐付けて提示する情報から取得できることが前提になる。Codex は取得できる。Claude Code はプロジェクト領域では起動結果のベースディレクトリで確かめた。ユーザー領域（`-g`）は実機で未確認で、場所を確かめられない場合は同梱スクリプトを使う Step の前で止まる。OpenCode・Hermes Agent・Gemini CLI・Muse Code は取得元が未検証のため、絶対パスが出ていれば使い、出ていなければ推測せず、同梱スクリプトを実行する Step の前で停止して報告する。

| 項目 | Claude Code | Codex | OpenCode |
|------|-------------|-------|----------|
| 配置場所 | `.claude/skills` | `.agents/skills` | `.opencode/skills`・`.claude/skills`・`.agents/skills`（同名は `.agents` が勝つ） |
| `npx skills add` の指定 | `-a claude-code` | `-a codex` | `-a codex`（`.agents/skills` に置かれる） |
| 起動 | `/create-html-report` | `$create-html-report`（説明に合う依頼なら暗黙にも起動） | 依頼文に `@create-html-report`、または説明に合う依頼での自動選択 |
| 非対話実行 | `claude -p` | `codex exec` | `opencode run` |

Codex・OpenCode へは `npx skills add Fandhe-AI/agent-util-skills --skill create-html-report -a codex -y` のように指定する（`.agents/skills` に置かれ、`.claude/skills` には触れない）。Claude Code へは `-a claude-code` を指定する。

### 引数

引数は置換されず、起動時の文字列としてそのまま渡る（Codex・OpenCode で実機確認済み。Claude Code では `$ARGUMENTS` を持たないスキルに `ARGUMENTS: <値>` が追記される）。スキルは「起動時に渡された文字列を引数とする」と読み、無ければ確認する。

```text
/create-html-report 四半期の比較レポート          # Claude Code
$create-html-report 四半期の比較レポート          # Codex
@create-html-report 四半期の比較レポート          # OpenCode（依頼文の中に書く）
```

### 起動時の承認の書き方

- 確認を省きたいときは、起動時の指示に「確認なしでコミットまで進めてよい」「この計画で実装してよい」のように書く。書かずに非対話で実行すると、スキルは書き込み前の確認で止まり、確認事項を報告して終わる。
- 起動を頼むこと自体（「コミットして」「Issue を実装して」）は承認にならない。
- 安全上の確認（秘密情報の検出、削除・公開範囲・保護設定の変更のような元に戻せない操作）は、起動時の指示では省けない。Codex は本文の文言だけでは守りきれないことがあり、`.codex/rules` の `prefix_rule`（`decision = "prompt"`）で実行側でも止められる（規約の「ユーザーへの確認と承認」節）。

### Hermes Agent・Gemini CLI・Muse Code での使い方

`-a codex` で `.agents/skills` に入れれば、Codex・OpenCode に加えて Gemini CLI・Hermes Agent・Muse Code も同じ場所から読む。専用のセットアップスキル（init / update 系）は Hermes Agent・Gemini CLI・Muse Code 用には作らない。

```bash
# 1 回で Codex・OpenCode・Gemini CLI・Hermes Agent・Muse Code に入れる（project の .agents/skills）
npx skills add Fandhe-AI/agent-util-skills --skill create-html-report -a codex -y
```

| ツール | 導入後に必要なこと | 根拠 |
|--------|--------------------|------|
| Gemini CLI | フォルダを trust する（未 trust だと project のスキルは 0 件）。AGENTS.md を読ませるなら設定の `context.fileName` に `["AGENTS.md","GEMINI.md"]` を置く。`gemini skills list` で確認する | trust と一覧は実測（0.41.2）。`context.fileName` は docs |
| Hermes Agent | `hermes skills trust` を実行する（実行前は 0 件）。`-a hermes-agent`（`.hermes/skills`）と併用しない。同名が両方にあると警告なしで両方とも一覧から消える | 実測（v1.0.3） |
| Muse Code | project のスキルは workspace を trust したときだけ読まれる。skills CLI に agent ID が無いので `-a codex` で入れる。`.claude/skills` も走査するため同名を両方に置くと重複し得る。`muse skills list` で確認する | docs のみ（未導入・未実測） |

- global に入れるとき、`-a codex -g` の `~/.agents/skills` は Codex・Gemini CLI・Muse Code が読む（出典は skills CLI と各ツールの docs で、実測ではない）。Hermes Agent は `-a hermes-agent -g`（`~/.hermes/skills`）で入れる。
- 引数は Hermes Agent・Gemini CLI・Muse Code とも `$ARGUMENTS` 置換に頼れない。起動時の依頼文として渡す（Gemini・Muse は docs に引数置換の記述が無く、いずれも未実測）。
- 指示ファイルは Hermes が `.hermes.md` > `AGENTS.override.md` > `AGENTS.md` > `CLAUDE.md`、Gemini が `GEMINI.md`、Muse が `AGENTS.md` / `CLAUDE.md` 等（いずれも docs）。
- 非対話での実行例は実測していないので載せない。スキルの起動の書き方・承認・sandbox の挙動も Hermes Agent・Gemini CLI・Muse Code では未確認である。規約と実測・docs の区別は [tool-neutral-skills.md](./.claude/rules/tool-neutral-skills.md) を参照。
- Codex の既定 sandbox は `.git`・`.agents`・`.codex` を読み取り専用にする。`codex exec` では昇格の要求が出ないため、`.git` に書くスキルは `.git` を書き込み可にした permissions で実行するか、ユーザーが自分で実行する。

## スキル一覧

### create-html-report

分析・比較・調査結果・進捗・計画を、意思決定しやすい自己完結 HTML レポートとして生成する。「HTML レポート作って」「レポートにまとめて」「比較を可視化」「グラフで見せて」「ガントチャート作って」「ダッシュボード風にまとめて」「見やすくまとめて」で使用する。

- データと伝えたい関係に応じて `bar` / `line` / `scatter` / `heatmap` / `waterfall` / `donut` / `radar` / `gantt` の 8 種類から適切な chart type を選定する
- Python 標準ライブラリのみで動く renderer（`scripts/render_report.py`）が中間 report spec（JSON）から単一 HTML ファイルを生成し、`scripts/validate_report.py` が 25 項目以上を機械検証する
- 外部 CDN・外部 font・外部 JavaScript library・外部 stylesheet・外部画像に依存せず、ページロード時に外部通信しない
- アクセシブル（WCAG 志向・色だけに依存しない・screen reader 対応）・レスポンシブ・dark mode・印刷対応
- 詳細は [skills/create-html-report/SKILL.md](skills/create-html-report/SKILL.md)、chart 選定・レポート設計・spec schema・a11y/セキュリティ規約は `references/` を参照

### setup-firebase-hosting

静的サイトを Firebase Hosting（Spark プラン・課金なし）で公開し、GitHub Actions から自動デプロイする環境をコードで構築する。「Firebase で公開したい」「無料でデプロイ」「CI からデプロイ」などで使用する。

- GCP プロジェクト作成・API 有効化・CI 用サービスアカウント発行・GitHub Secret/変数登録・`firebase.json` 生成・デプロイ workflow 生成までを `scripts/bootstrap-firebase.sh` で一括構築する
- 公開先は請求先アカウント未紐付けの Spark プランを既定とし、アクセス集中時も課金が発生しない設計
- サービスアカウント鍵の発行記録に基づく安全な鍵ローテーション、PR 起動 workflow への secret 非付与など、セキュリティを優先した構成をガイドする
- 詳細は [skills/setup-firebase-hosting/SKILL.md](skills/setup-firebase-hosting/SKILL.md)、GCP/Firebase 環境構築スクリプトは `scripts/bootstrap-firebase.sh` を参照

### create-pitch-deck

事業企画の専門家として、アイデア・要件文書から PO（プロダクトオーナー）承認会向け企画提案スライドを自己完結 HTML（フルスクリーン・キーボード操作・単一ファイル）で生成する。「ピッチデック作って」「企画スライドにまとめて」「プレゼン資料作って」「承認会用の資料を作って」などで使用する。PPTX は生成しない。

- 前半（前提と解釈・課題・解決アプローチ・対象範囲・勝ち筋）→後半（画面と操作の流れ・検証計画・承認いただきたい事項）の 10〜12 枚可変構成（固定8枚 + `screen_flow` 2〜4枚）。`←`/`→` キー・クリック・`R`（先頭へ）で操作し、`@media print` で PDF 配布用の1スライド1ページにも対応する
- 「画面と操作の流れ」（`screen_flow`、2〜4枚）は `create-design-doc` が生成した `wireframes/*.html` を読み込み、iframe の `srcdoc` として同一文書内に実寸埋め込みする（静止画は使わない）。ステップ送りに合わせて対象要素をスポットライト表示し、シナリオの場面ごとに「この画面がこう使われる」を説明する
- `scripts/build_slides.py` が deck spec（JSON）から HTML を生成し、`scripts/validate_slides.py`（Playwright）が全スライドを実際に遷移させながらはみ出し・自己完結性・inline JS の安全性・必須スライド配置を機械検証し、確認用に全スライドの PNG も撮影する
- `create-design-doc` と共有合意文書 `concept-brief.md` を介して整合し、事業企画とデザイン設計の食い違いを防ぐ（推奨実行順序: `create-design-doc` → `create-pitch-deck`）
- 詳細は [skills/create-pitch-deck/SKILL.md](skills/create-pitch-deck/SKILL.md)、deck spec の仕様は `references/deck-spec.md` を参照

### create-design-doc

UX/UI デザイナーの専門家として、アイデア・要件文書から UI/UX 設計資料一式（design-doc.md・画面遷移図・ストーリーボード・HTML ワイヤーフレーム・PC/モバイルスクリーンショット）を生成する。「UI設計して」「ワイヤーフレーム作って」「画面遷移図作って」「PO承認会用の画面説明資料を作って」などで使用する。

- 主役成果物は `storyboard.png`（縦長1枚。主要シナリオの流れに沿って各画面のスクリーンショット・表示要素の日本語説明・遷移条件を並べる）。`wireframes/*.html` / `screens/*.png` は実装用素材、`flow.png` は画面遷移の全体俯瞰という役割分担
- Figma ではなく自己完結 HTML ワイヤーフレームを採用し、Playwright（Chromium）でスクリーンショット・画面遷移図・ストーリーボードの PNG を生成する
- `scripts/check_overflow.py` が PC/モバイル双方の横スクロール崩れ・外部 CDN 依存の有無を機械検証する
- `create-pitch-deck` と共有合意文書 `concept-brief.md` を介して整合する
- 詳細は [skills/create-design-doc/SKILL.md](skills/create-design-doc/SKILL.md) を参照

### setup-github-pages

fandhe-frontend 公式サイトと同じデザイン・同じ仕組みの GitHub Pages ドキュメントサイトを構築・更新する。任意のリポジトリ（新規・既存）へ Rust 製 SSG・Markdown 管理・Actions 自動デプロイ・ブランド設定（nav.toml の [site]）までを一括で構築、または構築済みサイトのデザインとビルドの仕組みをスキルの最新版へ更新できる。「GitHub Pages で公開したい」「docs サイト作って」「Pages サイトを更新して」「デザインを最新にして」などで使用する。

- [fandhe-frontend の公式サイト](https://fandhe-ai.github.io/fandhe-frontend/)のデザイン・構成・機能（テーマ切替・検索・アクセシビリティ）をそのまま再利用
- 新規構築: Rust 製 SSG（fandhe-frontend の `crates/docs-site`）を固定 commit（`FF_REV`）の `cargo install --git` で導入して呼ぶため、ビルド・生成・デプロイすべてをローカル・CI の同じ入口で実行
- 構築済みサイトの更新: 構築済みのリポジトリでスキルを再実行すると、スキルの最新構成（生成器の固定 commit `FF_REV`・スクリプト・`pages.yml`）へ更新する。利用者のファイル（`site/`・`pages.yml` の追加 `paths`）は保持し、配置後に手を加えたスキル所有ファイルは上書きせず競合として止まる。Pages の設定は変更しない
- ブランド名・GitHub リンク・著作権・favicon などは `nav.toml` の `[site]` に記述する。旧 `brand.toml` が残る既存サイトの更新では、scaffold が `[site]` の移行案を表示するだけで `nav.toml` は自動編集しないため、案を確認して手動で `nav.toml` へ反映する
- `Fandhe-AI/actions` の共通 reusable workflow で GitHub Pages へ自動デプロイ
- 詳細は [skills/setup-github-pages/SKILL.md](skills/setup-github-pages/SKILL.md) を参照

### actions-usage-dashboard

org の GitHub Actions 利用分数（使用時間）を日次で集計し、claude.ai の Dashboard 型 Artifact で可視化する。作成・確認・更新の 3 用途に対応する。「Actions の使用時間を見せて」「無料枠の残りを確認して」「Actions のダッシュボードを作って」「ダッシュボードを更新して」などで使用する。

- 最重要の軸は料金区分（`paid` / `included` / `public_free` / `self_hosted`）で、全スクリプトとページで共通に使う
- 取得: `fetch_billing.py`（GitHub ホストランナー。billing usage API）と `fetch_jobs.py`（セルフホスト。jobs API と増分キャッシュ）。どちらも `gh api` 経由のみでトークンは扱わず、Python 標準ライブラリだけで動く
- 確認: `summarize.py` が Artifact を開かずにターミナルへ 20 行以内の要約とセルフホスト移行候補を出す
- 作成・更新: `build_dashboard.py` が Artifact へ書く JSON と batch を一括生成する。雛形 `templates/dashboard/index.html` は数値を持たない
- モデルはデータ本体の JSON を読まず、スクリプトが出す要約とパスだけを扱う。データを添付すると Artifact を開ける人は元データ（非公開リポ名を含む）を読める点に注意する
- 詳細は [skills/actions-usage-dashboard/SKILL.md](skills/actions-usage-dashboard/SKILL.md)、換算式・権限は [references/data-sources.md](skills/actions-usage-dashboard/references/data-sources.md) を参照

### secure-fill

ログイン情報（ID・パスワード・TOTP）とクレジットカードを手元の暗号化 DB に保管し、ラベルとブラウザの CDP エンドポイントだけで、値を LLM に見せずにフォームへ入力する。Claude Code・OpenClaw など組み込みの保管庫を持たないエージェント向け。「ログインを自動入力して」「パスワードを見せずに入力して」などで使用する。

- 保管は SQLite + AES-GCM。鍵は macOS のキーチェーン / Linux の Secret Service、無ければパスフレーズ（scrypt）
- 値は隠し入力か stdin だけで受け取る。登録は人が端末で行い、値をチャットに書かせない
- `fill` はページの origin を完全一致で確かめ（入力の直前にも再確認）、検証済みの欄の中で origin を確かめ直して値を設定する（確認と設定を 1 回の実行で行う）。送信はせず、戻り値は件数と origin だけ
- カードは毎回端末で y/N を確かめる（tty が無ければ拒否。運用上の歯止めで、技術的な強制ではない）
- 詳細は [skills/secure-fill/SKILL.md](skills/secure-fill/SKILL.md)、守れること・守れないことは [references/threat-model.md](skills/secure-fill/references/threat-model.md) を参照

各スキルのネットワーク・sandbox 実行要件は [docs/skill-network-requirements.md](docs/skill-network-requirements.md) を参照。

## リポジトリ構成

構成の詳細は [CLAUDE.md](./CLAUDE.md) を参照。

## vendored スキルの扱い

`.agents/skills/` 配下と `skills-lock.json` は [Fandhe-AI/agent-cli-skills](https://github.com/Fandhe-AI/agent-cli-skills)（開発ワークフロースキル 24 件）と [Fandhe-AI/agent-reference-skills](https://github.com/Fandhe-AI/agent-reference-skills)（`github-docs` / `anthropic-claude-code` / `anthropic-claude-code-extend` / `openai-codex` / `hermes-agent` / `google-gemini-cli` / `meta-muse-code`）からの **消費専用の取り込みコピー**である。`.github/workflows/update-external.yml` が日次で上流の変更を取り込み、`skills-lock.json` の `computedHash` を同期する。

- 本リポジトリ側で `.agents/skills/` を直接編集しない。修正は上流リポジトリへ行う
- 上流の `source` を持つ vendored スキルへ手元で修正を加えた場合の PR 作成・upstream 反映は `contribute-skill` スキル（vendored 側に含まれる）を使う
- 自前で管理する 7 スキル（`create-html-report` / `setup-firebase-hosting` / `create-pitch-deck` / `create-design-doc` / `setup-github-pages` / `actions-usage-dashboard` / `secure-fill`）だけが `skills/` 配下の実ディレクトリであり、通常の編集フロー（`skill-author` への委譲 + `update-docs`）に従う

## 関連リポジトリ

- [Fandhe-AI/agent-cli-skills](https://github.com/Fandhe-AI/agent-cli-skills) — 本リポジトリが移設元・vendoring 元とする開発ワークフロースキル集
- [Fandhe-AI/agent-reference-skills](https://github.com/Fandhe-AI/agent-reference-skills) — Claude Code / GitHub 等のリファレンススキル集（vendoring 元）
- [Fandhe-AI/template-skills](https://github.com/Fandhe-AI/template-skills) — スキルリポジトリの共通構成テンプレート。新しいスキルリポジトリはこのテンプレートから作成する
