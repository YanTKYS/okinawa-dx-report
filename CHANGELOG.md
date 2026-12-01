# CHANGELOG

## 未リリース（検証ブランチ）

### 閲覧ページに「御庭（M案）」を適用（独立適用検証・Issue 4）

- 使用Skill：`m-courtyard-ui`（metadata.version `0.3.0-dev`）。同梱ZIP `m-courtyard-ui.zip`（コミット `30b1ccc97d4f4709c23a9ac525cc1b6984483c3d`）の SKILL.md・references・assets・LICENSE のみをデザイン資料として使用。
- `assets/m-courtyard-ui/` にトークン（`tokens.css`）・瓦の図形（`courtyard.svg`）・`LICENSE`（MIT許諾文の全文）を取り込み。`index.html` のルートに `.mc-theme` を付与。
- `assets/style.css`：配色を御庭のトークンへ割り当て（既存の変数名は維持）。濃色ヘッダー＋金の二重罫、朱の柱＋金の二重罫の作業面（結論）、選択市の台帳 `.mc-record`、選択中の市の枠（カード・比較ペア・根拠資料）を朱の柱で統一、フォーカス表示、強制カラー対応を追加。
- `assets/app.js`：「5. 選択市の相対的位置」の見出し部分のみ、選択市の台帳（市名を主題に、団体コード・組織類型を左右の参照値として表示）へ変更。採点・集計・相関計算・CSV読込・URL処理は変更なし。
- `README.md`：画面設計の説明を現行仕様へ更新。
- 変更前後のスクリーンショット：`docs/verification/courtyard/`（検証用。正式採用時の扱いはレビューで判断）。
