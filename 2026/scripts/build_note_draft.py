#!/usr/bin/env python3
import json
from pathlib import Path

ROOT = Path("/home/mrkw/projects/best-albums-2026")
items = json.loads((ROOT / "data" / "albums.json").read_text(encoding="utf-8"))
top10 = [x for x in items if x["tier"] == "top10"]
top30 = [x for x in items if x["tier"] == "top30"]

lines = [
    "# 2026年 個人的ベストアルバム100選 — まずは Top 10 の振り返り",
    "",
    "2026年もあっという間に暮れてきました。",
    "今年もたくさんの音楽に出会い、最終的に「個人的ベストアルバム100枚」として整理しました。",
    "",
    "100枚すべてをnoteに縦に並べるとかなり長くなってしまうため、**全100枚のアーカイブ（正方形ジャケット一覧・11〜30位ショート紹介・アルファベット順フィルター付き）は GitHub Pages の特設ページ**にまとめています。",
    "",
    "- **Best Albums of 2026 — Personal Top 100（特設ページ）**：`https://<your-github-id>.github.io/best-albums-2026/`（※公開後にURLを差し替え）",
    "",
    "このnote記事では、その中から**順位を確定させた Top 10** を抜粋してご紹介します。",
    "",
    "---",
    "",
    "## 2026年 ベストアルバム Top 10（順位確定）",
    "",
]

for it in top10:
    lines.append(f"### {it['rank']}位：{it['artist']}『{it['title']}』")
    meta = [m for m in [it.get("release_date", ""), it.get("genre", "")] if m]
    if meta:
        lines.append("- " + " / ".join(meta))
    if it.get("artist_overview"):
        lines.append("")
        lines.append(it["artist_overview"])
    if it.get("album_overview"):
        lines.append("")
        lines.append(it["album_overview"])
    lines.append("")
    if it.get("key_track_url"):
        kt = f"『{it['key_track_title']}』" if it.get("key_track_title") else ""
        lines.append(f"- **おすすめ曲{kt}：** {it['key_track_url']}")
    if it.get("ytm_url"):
        lines.append(f"- **アルバム（YouTube Music）：** {it['ytm_url']}")
    if it.get("note_url"):
        lines.append(f"- **個別レビュー記事：** {it['note_url']}")
    lines.append("")
    lines.append("---")
    lines.append("")

lines += [
    "## 11位〜30位（順不同・30位圏内）",
    "",
    "ここからは順位をつけきれない愛聴盤20枚です。特設ページではジャケット画像・ショート紹介・おすすめ曲リンクをまとめています。",
    "",
]
for it in top30:
    lines.append(f"- {it['artist']}『{it['title']}』")

lines += [
    "",
    "## 31位〜100位（順不同・アルファベット順）",
    "",
    "残り70枚は、ジャケット画像とタイトルで一覧できるギャラリー形式で特設ページに掲載しています。",
    "気になるジャケットからぜひ聴いてみてください。",
    "",
    "- **全100枚の特設ページはこちら：** `https://<your-github-id>.github.io/best-albums-2026/`（※公開後にURLを差し替え）",
]

out = ROOT / "note_intro_draft.md"
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"Wrote {out}")
