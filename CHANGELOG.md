# CHANGELOG

## 未リリース（検証ブランチ）

### faviconの設定（Issue 8）

- `index.html`：SVG favicon を data URI で埋め込み（朱の地に生成りの棒グラフ、金の基線。配色は御庭に合わせた）。結果の傾向を示唆しないよう、棒は右上がりにしていない。外部依存・追加ファイルなし。画面の表示・機能は変更なし。

### 市別比較表に「道の駅の彩り」を適用（独立適用検証・第3弾・Issue 6）

- 使用Skill：`itoman-michinoeki-ui`（YanTKYS/itoman-design、固定コミット `819bbd9ea59f9cebff43eb96f8efb9d92a2c00a9`）の SKILL.md のみをデザイン指示として参照。文章・コードの転用はなし。
- `index.html`：「8. 市別比較表」のツールバーと表の間に、比べる指標の選択（押下状態つきボタン群）と市別の比較帯を追加。フッターに出典表示を追加。
- `assets/app.js`：`COMPARE_AXES`（表の既存の数値列6つ）と `renderCompare`。表の検索・絞り込み・並べ替えの結果をそのまま使い、棒は指標ごとに全11市共通の尺度。採点・集計・相関計算・CSV読込・URL処理は変更なし。
- `assets/style.css`：比較領域に限って配色（紫＝選択中の指標、橙の縁＝候補の区切り）・明朝体見出し・候補間16px・狭幅の縦積み（軸名と単位を各市で繰り返す）・印刷・強制カラーを追加。

### 閲覧ページに「御庭（M案）」を適用（独立適用検証・Issue 4）

- 使用Skill：`m-courtyard-ui`（metadata.version `0.3.0-dev`）。同梱ZIP `m-courtyard-ui.zip`（コミット `30b1ccc97d4f4709c23a9ac525cc1b6984483c3d`）の SKILL.md・references・assets・LICENSE のみをデザイン資料として使用。
- `assets/m-courtyard-ui/` にトークン（`tokens.css`）・瓦の図形（`courtyard.svg`）・`LICENSE`（MIT許諾文の全文）を取り込み。`index.html` のルートに `.mc-theme` を付与。
- `assets/style.css`：配色を御庭のトークンへ割り当て（既存の変数名は維持）。濃色ヘッダー＋金の二重罫、朱の柱＋金の二重罫の作業面（結論）、選択市の台帳 `.mc-record`、選択中の市の枠（カード・比較ペア・根拠資料）を朱の柱で統一、フォーカス表示、強制カラー対応を追加。
- `assets/app.js`：「5. 選択市の相対的位置」の見出し部分のみ、選択市の台帳（市名を主題に、団体コード・組織類型を左右の参照値として表示）へ変更。採点・集計・相関計算・CSV読込・URL処理は変更なし。
- `README.md`：画面設計の説明を現行仕様へ更新。
- 変更前後のスクリーンショット：`docs/verification/courtyard/`（検証用。正式採用時の扱いはレビューで判断）。
