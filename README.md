# Best Albums Archive

年別の個人的ベストアルバム・アーカイブ（GitHub Pages）です。

- **2026**：[https://best-albums.vercel.app/2026/](https://best-albums.vercel.app/2026/)（`./2026/`）
  - Top 10：順位確定・アーティスト／アルバム概略・おすすめ曲リンク
  - Top 11〜30：順不同の「Top 30圏内」
  - Top 31〜100：ジャケットとタイトルで一覧できるアルファベット順ギャラリー

## 次年（2027年以降）の作り方

1. `2026/` の構成（`data/`, `scripts/`, `index.html`, `styles.css`, `app.js`, `images/`）をベースに `2027/` フォルダを作成する。
2. `2027/data/` と `2027/scripts/` でデータ抽出・ジャケット取得・HTML生成を行い、トップの `./index.html` から `2027/` へのリンクを追加する。
