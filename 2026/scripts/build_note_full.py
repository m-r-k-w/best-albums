#!/usr/bin/env python3
import json
import re
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path("/home/mrkw/projects/best-albums/2026")
DATA_FILE = ROOT / "data" / "albums.json"
OUT_DIR = Path("/home/mrkw/projects/YTM_PlayList/blog_drafts")
OUT_MD = OUT_DIR / "261230_BreatheTheMusic_BestAlbums2026_Top100_v1.md"
OUT_IMG = OUT_DIR / "261230_BreatheTheMusic_BestAlbums2026_Top100_header.jpg"


def to_da_dearu(text: str) -> str:
    """Convert polite です/ます endings lightly to Breathe the Music's calm である/だ tone."""
    t = text.strip()
    replacements = [
        ("となっています。", "となっている。"),
        ("されています。", "されている。"),
        ("集めています。", "集めている。"),
        ("確立してきました。", "確立してきた。"),
        ("描いています。", "描いている。"),
        ("描き出しています。", "描き出している。"),
        ("続けています。", "続けている。"),
        ("知られています。", "知られている。"),
        ("築いています。", "築いている。"),
        ("制作しています。", "制作している。"),
        ("昇華した印象的な作品です。", "昇華した印象的な作品である。"),
        ("書き上げられました。", "書き上げられた。"),
        ("仕上がっています。", "仕上がっている。"),
        ("仕上がりです。", "仕上がりである。"),
        ("響かせた作品です。", "響かせた作品である。"),
        ("象徴する1枚です。", "象徴する1枚である。"),
        ("コラボレーションです。", "コラボレーションである。"),
        ("作品です。", "作品である。"),
        ("1枚です。", "1枚である。"),
        ("グループです。", "グループである。"),
        ("魅力です。", "魅力である。"),
        ("担当。", "担当した。"),
    ]
    for a, b in replacements:
        t = t.replace(a, b)
    t = re.sub(r"です。", "である。", t)
    t = re.sub(r"ます。", "る。", t)
    return t


def build_header_image(top10):
    # 1280 x 670 clean 5x2 grid mosaic of Top 10 square covers on warm off-white canvas
    W, H = 1280, 670
    canvas = Image.new("RGB", (W, H), (245, 243, 238))
    cols, rows = 5, 2
    pad_x, pad_y, gap = 64, 58, 22
    cell_w = (W - 2 * pad_x - (cols - 1) * gap) // cols
    cell_h = (H - 2 * pad_y - (rows - 1) * gap) // rows
    side = min(cell_w, cell_h)
    total_w = cols * side + (cols - 1) * gap
    total_h = rows * side + (rows - 1) * gap
    start_x = (W - total_w) // 2
    start_y = (H - total_h) // 2

    draw = ImageDraw.Draw(canvas)
    for idx, it in enumerate(top10[:10]):
        c = idx % cols
        r = idx // cols
        x = start_x + c * (side + gap)
        y = start_y + r * (side + gap)
        cov_path = ROOT / it["cover"]
        if cov_path.exists():
            im = Image.open(cov_path).convert("RGB").resize((side, side), Image.Resampling.LANCZOS)
            # subtle shadow
            draw.rectangle([x + 3, y + 4, x + side + 3, y + side + 4], fill=(224, 220, 212))
            canvas.paste(im, (x, y))

    canvas.save(OUT_IMG, "JPEG", quality=90, optimize=True)
    print(f"Saved header image: {OUT_IMG}")


def main():
    items = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    top10 = [x for x in items if x["tier"] == "top10"]
    top30 = [x for x in items if x["tier"] == "top30"]
    rest = [x for x in items if x["tier"] == "rest"]

    build_header_image(top10)

    lines = [
        "## 【2026年総括】個人的ベストアルバム100選 — 静かに、何度も戻ってきた100枚",
        "",
        "今年もまた、季節の変わり目ごとに新しい音と出会い、気づけば手元に多くのアルバムが残った。",
        "2026年によく聴いた個人的なベストアルバムを、100枚として記録しておく。",
        "",
        "すべてに厳密な順位をつけることは難しいため、構成は次の三層に分けた。",
        "",
        "- **Top 10（#1〜#10）**：順位を確定させた作品。アーティストの輪郭と作品の概要、おススメの1曲とともに振り返る。",
        "- **11〜30位（順不同・Top 30圏内）**：順位こそつけないが、一年を通じて何度も再生した20枚。",
        "- **31〜100位（順不同・アルファベット順）**：2026年の風景をともに作ってくれた70枚。",
        "",
        "気になる1枚があれば、ぜひ音を再生しながら読んでほしい。",
        "",
        "---",
        "",
        "## Top 10（順位確定）",
        "",
    ]

    for it in top10:
        lines.append(f"### #{it['rank']} {it['artist']}『{it['title']}』")
        lines.append("")
        if it.get("release_date"):
            lines.append(f"- **Release:** {it['release_date']}")
        if it.get("genre"):
            lines.append(f"- **Genre:** {it['genre']}")
        if it.get("ytm_url"):
            lines.append(f"- **Album Link:** {it['ytm_url']}")
        if it.get("note_url"):
            lines.append(f"- **個別記事:** {it['note_url']}")
        lines.append("")
        if it.get("artist_overview"):
            lines.append(to_da_dearu(it["artist_overview"]))
            lines.append("")
        if it.get("album_overview"):
            lines.append(to_da_dearu(it["album_overview"]))
            lines.append("")
        if it.get("key_track_url"):
            kt = f"『{it['key_track_title']}』" if it.get("key_track_title") else ""
            lines.append(f"- **おススメの1曲：{kt}**")
            lines.append("")
            lines.append(it["key_track_url"])
            lines.append("")
        lines.append("---")
        lines.append("")

    lines += [
        "## 11〜30位（順不同・Top 30圏内）",
        "",
        "ここからは、順位をつけきれない愛聴盤20枚である。",
        "ジャンルや出身もさまざまだが、いずれも2026年の生活のなかで確かな居場所を持っていた作品だ。",
        "",
    ]

    for it in top30:
        lines.append(f"### {it['artist']}『{it['title']}』")
        meta = []
        if it.get("genre"):
            meta.append(it["genre"])
        if it.get("ytm_url"):
            meta.append(f"Album: {it['ytm_url']}")
        if meta:
            lines.append("- " + " / ".join(meta))
        blurb = (it.get("short_blurb") or "").strip()
        if blurb:
            lines.append(to_da_dearu(blurb))
        if it.get("key_track_url"):
            kt = f"『{it['key_track_title']}』" if it.get("key_track_title") else ""
            lines.append(f"- **おススメの1曲：{kt}** {it['key_track_url']}")
        lines.append("")

    lines += [
        "---",
        "",
        "## 31〜100位（順不同・アルファベット順）",
        "",
        "最後に、今年の聴取体験を豊かにしてくれた70枚をアルファベット順で並べておく。",
        "",
    ]

    for it in rest:
        lines.append(f"- {it['artist']}『{it['title']}』")

    lines += [
        "",
        "---",
        "",
        "こうして100枚を並べてみると、その年に自分がどのような温度や余白を求めていたかが静かに浮かび上がってくる。",
        "また来年も、良い音と出会える一年でありたい。",
        "",
    ]

    OUT_MD.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote note article draft: {OUT_MD} ({len(lines)} lines)")


if __name__ == "__main__":
    main()
