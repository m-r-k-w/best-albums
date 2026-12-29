#!/usr/bin/env python3
import json
from pathlib import Path

ROOT = Path("/home/mrkw/projects/best-albums-2026")
DATA_FILE = ROOT / "data" / "albums.json"
OUT_HTML = ROOT / "docs" / "index.html"


def main():
    items = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    # Keep embedded JSON lightweight: omit source_md and unused long fields for tier=rest
    slim = []
    for it in items:
        if it["tier"] == "top10":
            slim.append({
                "id": it["id"],
                "rank": it["rank"],
                "tier": "top10",
                "artist": it["artist"],
                "title": it["title"],
                "release_date": it["release_date"],
                "genre": it["genre"],
                "artist_overview": it["artist_overview"],
                "album_overview": it["album_overview"],
                "key_track_title": it["key_track_title"],
                "key_track_url": it["key_track_url"],
                "ytm_url": it["ytm_url"],
                "note_url": it["note_url"],
                "cover": it["cover"],
            })
        elif it["tier"] == "top30":
            slim.append({
                "id": it["id"],
                "tier": "top30",
                "artist": it["artist"],
                "title": it["title"],
                "genre": it["genre"],
                "short_blurb": it["short_blurb"],
                "key_track_title": it["key_track_title"],
                "key_track_url": it["key_track_url"],
                "ytm_url": it["ytm_url"],
                "cover": it["cover"],
            })
        else:
            slim.append({
                "id": it["id"],
                "tier": "rest",
                "artist": it["artist"],
                "title": it["title"],
                "cover": it["cover"],
            })

    embedded = json.dumps(slim, ensure_ascii=False).replace("</", "<\\/")

    html = f"""<!doctype html>
<html lang="ja">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Best Albums of 2026 — Personal Top 100</title>
  <meta name="description" content="2026年 個人的ベストアルバム100選。Top 10は順位確定・レビュー付き、11〜30位は順不同・おすすめ曲リンク付き、31〜100位はアルファベット順ギャラリー。">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@600;700&family=Inter:wght@400;500;600;700&family=Noto+Sans+JP:wght@400;500;700&family=Shippori+Mincho:wght@600;700&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="styles.css">
</head>
<body>
  <header class="site-hero">
    <div class="hero-inner">
      <p class="hero-kicker">Year-End Archive · 2026</p>
      <h1 class="hero-title">Best Albums of 2026</h1>
      <p class="hero-lead">2026年の個人的ベストアルバム100枚</p>
      <ul class="hero-list">
        <li>Top 10まで：順位を確定させてアーティスト／アルバム概略とおすすめ曲リンクを収録</li>
        <li>Top 11〜30位：順不同の「Top 30圏内」</li>
        <li>Top 31〜100位：ジャケットとタイトルで一覧できるアルファベット順ギャラリー</li>
      </ul>
    </div>
  </header>

  <nav class="sticky-nav" aria-label="Section navigation">
    <div class="nav-inner">
      <div class="nav-links">
        <a href="#top-10">Top 10</a>
        <a href="#top-30">11–30</a>
        <a href="#all-100">31–100</a>
      </div>
      <a class="nav-note-link" href="#top-10">↑ Topへ戻る</a>
    </div>
  </nav>

  <main>
    <section class="section-block" id="top-10">
      <div class="section-header">
        <h2 class="section-title">Top 10</h2>
        <p class="section-meta">順位確定（#01 – #10）</p>
      </div>
      <div class="top10-list" id="top10-list"></div>
    </section>

    <section class="section-block" id="top-30">
      <div class="section-header">
        <h2 class="section-title">Top 30 Select</h2>
        <p class="section-meta">順不同・30位圏内（20作品）</p>
      </div>
      <div class="top30-grid" id="top30-grid"></div>
    </section>

    <section class="section-block" id="all-100">
      <div class="section-header">
        <h2 class="section-title">More Favorites 31–100</h2>
        <p class="section-meta">順不同・アルファベット順（70作品）</p>
      </div>
      <div class="rest-controls">
        <div class="alpha-bar" id="alpha-bar" aria-label="Alphabetical filter"></div>
        <input class="search-input" id="rest-search" type="search" placeholder="アーティスト名・タイトルで絞り込み…" aria-label="Filter albums">
      </div>
      <div class="rest-grid" id="rest-grid"></div>
    </section>
  </main>

  <footer class="site-footer">
    <p>Personal Best Albums of 2026 — Top 100 Archive</p>
  </footer>

  <script id="albums-data" type="application/json">{embedded}</script>
  <script src="app.js"></script>
</body>
</html>
"""
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Built {OUT_HTML} ({len(slim)} albums)")


if __name__ == "__main__":
    main()
