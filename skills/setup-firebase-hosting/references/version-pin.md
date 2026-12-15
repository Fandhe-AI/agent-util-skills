<!-- source: skills/setup-firebase-hosting/SKILL.md のfirebase-tools のバージョン固定と更新手順（決め方・更新手順）（SKILL.md から逐語で移した） -->
<!-- 最終確認日: 2026-12-16 -->
<!-- 取得状況: ✅ SKILL.md の記述を変更せずに移した（挙動の正は scripts/ と tests/） -->

# firebase-tools 固定版の決め方と更新手順

SKILL.md の「firebase-tools のバージョン固定と更新手順」から移した。固定の理由（Why）と fail-closed は SKILL.md に残してある。`FIREBASE_TOOLS_VERSION` を更新するときに開く。

**固定版の決め方**:
1. `npm view firebase-tools version` で現在の latest を確認する
2. `npm view firebase-tools repository.url` が `firebase/firebase-tools` であることを確認する
3. `npm view firebase-tools time --json` 等で公開日時が不自然でないことを確認する

**更新手順**:
1. Step 4 フェンス・Step 6 フェンスの両方の `FIREBASE_TOOLS_VERSION` を**同一コミット**で更新する（値は完全一致させる。実行フェンスが独立シェルで実行され得るため両フェンスに代入が必要）
2. `node --test skills/setup-firebase-hosting/tests/*.mjs` で exact semver・全出現一致・実行行の固定を検証する
3. 1 リポジトリで実際に実行し、差分が正常であることを確認する
4. `chore(setup-firebase-hosting): firebase-tools を X.Y.Z へ更新` でコミットする
