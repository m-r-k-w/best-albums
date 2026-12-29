#!/usr/bin/env python3
import json
import os
import re
from pathlib import Path

RAW_LIST = """Metropolis Ensemble, Erik Hall, Sandbox Percussion『 Canto Ostinato』
Bialystocks『Savanna』
Christian Löffler『Until We Meet Again』
Liz Lawrence『Vespers』
American Football『American Football (LP4)』
Lucid Express『Instant Comfort』
Aaron Joseph Russo『CRUD』
Shapes Like People『Under the Rainbow』
Krizia『The Deads』
Trooper Salute『友達がいました』
Ashe『The Girl Of Your Dreams』
Sparkler『Glidewinder』
Leon Bridges『Happiness Anytime』
Slow Fiction『dollhouse』
The Olympians『In Search of a Revival』
Cautious Clay『The Hours: Complete』
John Beltran, Placid Angles『Canada』
Sunday (1994)『Devotion [Deluxe]』
Unwed Sailor『High Remembrance』
LUCKY TAPES『Homebound』
Lizzy McAlpine『Angel』
Suki Waterhouse『Loveland』
MONO NO AWARE『Passion Tours』
Vacations『Pursuit of Anything』
Swapmeet『Mount Zero』
Orchid Mantis『sincerity』
Bassvictim『?』
Mallory Hawk『Chinook』
Fenne Lily『Win Win』
Cindy『Another Country』
Spangle call Lilli line『lull』
MASS OF THE FERMENTING DREGS『Iwaou』
Eiafuawn『Endless Body』
Adam O'Farrill『ELEPHANT』
Mitski『Nothing's About to Happen to Me』
atmos bloom『Everythingness』
Sean Solomon『The World Is Not Good Enough (Deluxe)』
Tokyo Shoegazer『Remains』
The New Tigers『4』
Victory『Confessions Of A Lonely Girl』
Vona Vella『Carnival』
Absolutely Yours『Desire Path』
The Orielles『Only You Left』
Neon Ion『Laugh Now, Cry Later』
beabadoobee『Pylon』
The Sewing Club『Sew』
Touch Girl Apple Blossom『Graceful』
Jobi Riccio『Face The Feeling』
Litvar『Being Here』
god of war, They Are Gutting a Body of Water, Hooky『molly picture』
Last Dinosaurs『Wellnxss』
paranoid void『Action』
Starter Car『Afterlight』
Sophie May『Stars and Teeth』
SOAK『decembers』
The Cat's Miaow『When You Smiled And Turned Away』
The Same Sky『Haunting in the Mountains』
Josefin Öhrn『Cherry』
Johnny Stimson『is any of this even real?』
Girl Scout『Brink』
Juice Webster『Kind of Fantasy』
Olive Jones『For Mary』
Charlotte Day Wilson『Patchwork』
DJ OKAWARI『Fade』
The Leaf Library『After The Rain, Strange Seeds』
HYUKOH『33』
Wendy Wander『The House Of』
Mammal Hands『Circadia』
Avalon Emerson『Written into Changes』
Joel Ross『Gospel Music』
Dinosaur Jr.『There Near』
Squirrel Flower『Say a Prayer to the Gods of Getting Going』
Westside Cowboy『It Goes On』
LOTTE『Lotte』
Tiny Habits『Keepers』
EVISBEATS, Kazuhiko Maeda『Smrti』
Tokyo Tea Room『Feel Forever』
Bayonne『Filters』
Nu Genea『People of the Moon』
Penelope Isles『3』
drug bug『Hell for a Basement』
Remi Wolf『Mud』
Hi-Lo Jack, Lawrence, Stolen Jars, DAP The Contract『Group Project』
Helen『Linda's Head』
Under The Big Bright Yellow Sun『Virada』
FKJ『Tyber』
Schaefer Llana『Full Circle』
Purple Pilgrims『Given to the Night』
Synthetic Friend『Catching the Outlines』
Anna Tivel『Animal Poem B-Sides』
Gingersamm『Namae』
Pixie McCann『Indigo, Vibrant and New』
Jillian Lake『Is All This Mess Mine?』
Chloé Antoniotti『Mana』
Blaize Jenkins『Weight of my Words』
Allison De Groot、Rich Ruth『Allison de Groot & Rich Ruth』
Park Bird『Ring Road』
David Moore『Graze the Bell』
CITADEL MUSIC、ORANCHA『TAPES BRAZIL』
Booker Stardrum『Close-up On The Outside』""".strip().splitlines()

BLOG_DIR = Path("/home/mrkw/projects/YTM_PlayList/blog_drafts")
PUBLISH_LOG = BLOG_DIR / "PUBLISH_LOG.md"
OUT_DIR = Path("/home/mrkw/projects/best-albums-2026/data")
OUT_DIR.mkdir(parents=True, exist_ok=True)


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9\u3040-\u30ff\u4e00-\u9fff]+", "", s.lower())


def strip_refs(text: str) -> str:
    text = re.sub(r"（[※*]\d+[^）]*）", "", text)
    text = re.sub(r"\([※*]\d+[^)]*\)", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def slugify(artist: str, title: str, idx: int) -> str:
    raw = f"{idx:03d}-{artist}-{title}".lower()
    raw = re.sub(r"[^a-z0-9]+", "-", raw).strip("-")
    return raw[:72].rstrip("-")


def parse_publish_log():
    rows = []
    if not PUBLISH_LOG.exists():
        return rows
    for line in PUBLISH_LOG.read_text(encoding="utf-8", errors="ignore").splitlines():
        if not line.startswith("|"):
            continue
        parts = [p.strip() for p in line.strip("|").split("|")]
        if len(parts) < 7 or parts[0] in ("#", "---") or set(parts[0]) == {"-"}:
            continue
        artist, album, draft, status, ytm_url, note_url = parts[1:7]
        pub_date = parts[7] if len(parts) > 7 else ""
        # Clean markdown link or dash
        ytm_clean = ""
        m = re.search(r"https?://\S+", ytm_url)
        if m:
            ytm_clean = m.group(0).rstrip(")")
        note_clean = ""
        m = re.search(r"https?://note\.com/\S+", note_url)
        if m:
            note_clean = m.group(0).rstrip(")")
        rows.append({
            "artist": artist,
            "album": album,
            "artist_norm": norm(artist),
            "album_norm": norm(album),
            "draft": draft.strip("` "),
            "status": status,
            "ytm_url": ytm_clean,
            "note_url": note_clean,
            "pub_date": pub_date,
        })
    return rows


def collect_md_files():
    mds = []
    for p in sorted(BLOG_DIR.rglob("*.md")):
        if p.name == "PUBLISH_LOG.md":
            continue
        mds.append((p, norm(p.name)))
    # Prefer higher version (v2 > v1) and Done over draft? Actually newest version
    mds.sort(key=lambda x: x[0].name, reverse=True)
    return mds


def parse_md(md_path: Path):
    txt = md_path.read_text(encoding="utf-8", errors="ignore")
    data = {
        "release_date": "",
        "genre": "",
        "ytm_url": "",
        "key_track_title": "",
        "key_track_url": "",
        "key_track_desc": "",
        "artist_overview": "",
        "album_overview": "",
        "sound_desc": "",
        "world_desc": "",
    }
    m = re.search(r"\*\*Release:\*\*\s*(.+)", txt)
    if m:
        data["release_date"] = m.group(1).strip()
    m = re.search(r"\*\*Genre:\*\*\s*(.+)", txt)
    if m:
        data["genre"] = m.group(1).strip()
    m = re.search(r"\*\*Album Link:\*\*\s*(https?://\S+)", txt)
    if m:
        data["ytm_url"] = m.group(1).strip()
    m = re.search(r"\*\*おススメの1曲[：:]\s*『([^』]+)』\*\*", txt)
    if m:
        data["key_track_title"] = m.group(1).strip()
    m = re.search(r"(https://(?:www\.)?(?:youtube\.com/watch\?v=|youtu\.be/)[^\s)]+)", txt)
    if m:
        data["key_track_url"] = m.group(1).strip()

    # Key track description (lines right after おススメの1曲 until ※ぜひ or blank/---)
    kt_block = re.search(r"\*\*おススメの1曲[：:].+?\*\*\s*\n(.+?)(?:\n\s*※ぜひ|\n\s*https://|\n---)", txt, re.S)
    if kt_block:
        lines = [strip_refs(l.strip()) for l in kt_block.group(1).splitlines() if l.strip()]
        data["key_track_desc"] = " ".join(lines)

    # Artist / album intro paragraphs between the second '---' and '### この作品について'
    sections = txt.split("\n---\n")
    intro_candidates = []
    for sec in sections:
        if "この作品について" in sec or "おススメの1曲" in sec or "Album Link:" in sec or "### 注釈" in sec or "このアーティストが好きなら" in sec:
            continue
        cleaned = strip_refs(sec)
        if len(cleaned) >= 40:
            paras = [strip_refs(p) for p in sec.strip().split("\n\n") if len(strip_refs(p)) >= 25]
            intro_candidates.extend(paras)
    if intro_candidates:
        data["artist_overview"] = intro_candidates[0]
        if len(intro_candidates) >= 2:
            data["album_overview"] = " ".join(intro_candidates[1:3])

    # Sound & World sections
    ms = re.search(r"\*\*サウンド\*\*\s*\n(.+?)(?=\n-\s*\*\*世界観|\n---|\n\*\*このアーティスト)", txt, re.S)
    if ms:
        data["sound_desc"] = strip_refs(re.sub(r"\n+", " ", ms.group(1)))
    mw = re.search(r"\*\*世界観\*\*\s*\n(.+?)(?=\n---|\n\*\*このアーティスト|\n### )", txt, re.S)
    if mw:
        data["world_desc"] = strip_refs(re.sub(r"\n+", " ", mw.group(1)))

    return data


def match_publish_log(artist: str, title: str, log_rows):
    na = norm(artist)
    nt = norm(title)
    na_first = norm(re.split(r"[,、]", artist)[0])
    # Exact artist + album
    for r in log_rows:
        if (na_first and na_first in r["artist_norm"] or r["artist_norm"] in na) and (nt and (nt in r["album_norm"] or r["album_norm"] in nt)):
            return r
    # Strong title match (length >= 6)
    if len(nt) >= 6:
        for r in log_rows:
            if nt == r["album_norm"]:
                return r
    return None


def match_md(artist: str, title: str, md_files, log_row=None):
    if log_row and log_row["draft"]:
        draft_stem = re.sub(r"_v\d+\.md$", "", log_row["draft"])
        draft_norm = norm(draft_stem)
        for p, nf in md_files:
            if p.name == log_row["draft"] or (draft_norm and draft_norm in nf):
                return p
    na_first = norm(re.split(r"[,、]", artist)[0])
    nt = norm(title)
    # Prefer both artist & title
    for p, nf in md_files:
        if na_first and nt and na_first[:6] in nf and nt[:6] in nf:
            return p
    if na_first and len(na_first) >= 6 and len(nt) <= 2:
        for p, nf in md_files:
            if na_first in nf:
                return p
    if len(nt) >= 6:
        for p, nf in md_files:
            if nt in nf:
                return p
    return None


def main():
    log_rows = parse_publish_log()
    md_files = collect_md_files()
    items = []
    missing_md = []

    for i, line in enumerate(RAW_LIST):
        m = re.match(r"(.+?)『(.+?)』", line)
        if not m:
            raise ValueError(f"Cannot parse line {i+1}: {line}")
        artist, title = m.group(1).strip(), m.group(2).strip()
        rank = i + 1
        tier = "top10" if rank <= 10 else ("top30" if rank <= 30 else "rest")
        log_row = match_publish_log(artist, title, log_rows)
        md_path = match_md(artist, title, md_files, log_row)
        md_data = parse_md(md_path) if md_path else {}

        ytm_url = md_data.get("ytm_url") or (log_row["ytm_url"] if log_row else "")
        note_url = log_row["note_url"] if log_row else ""

        # Compose concise album overview if missing
        album_overview = md_data.get("album_overview") or ""
        if not album_overview and md_data.get("sound_desc"):
            album_overview = md_data["sound_desc"]

        # Short blurb for Top 11-30 (first sentence or ~110 chars)
        blurb_src = md_data.get("album_overview") or md_data.get("artist_overview") or md_data.get("sound_desc") or ""
        m_sent = re.match(r"^(.+?。)", blurb_src)
        short_blurb = m_sent.group(1) if m_sent else blurb_src[:120]

        if not md_path:
            missing_md.append(f"{rank}. {artist}『{title}』")

        items.append({
            "id": rank,
            "slug": slugify(artist, title, rank),
            "rank": rank if tier == "top10" else None,
            "tier": tier,
            "artist": artist,
            "title": title,
            "release_date": md_data.get("release_date", ""),
            "genre": md_data.get("genre", ""),
            "ytm_url": ytm_url,
            "note_url": note_url,
            "key_track_title": md_data.get("key_track_title", ""),
            "key_track_url": md_data.get("key_track_url", ""),
            "key_track_desc": md_data.get("key_track_desc", ""),
            "artist_overview": md_data.get("artist_overview", ""),
            "album_overview": album_overview,
            "sound_desc": md_data.get("sound_desc", ""),
            "world_desc": md_data.get("world_desc", ""),
            "short_blurb": short_blurb,
            "cover": "",
            "has_md": bool(md_path),
            "source_md": str(md_path) if md_path else "",
        })

    # Alphabetical order for tier == "rest" (by artist display name, case-insensitive, ignoring leading "The " only? Keep simple casefold)
    rest = [it for it in items if it["tier"] == "rest"]
    rest.sort(key=lambda x: re.sub(r"^the\s+", "", x["artist"].lower()))
    final = [it for it in items if it["tier"] != "rest"] + rest

    out_path = OUT_DIR / "albums.json"
    out_path.write_text(json.dumps(final, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Wrote {len(final)} albums to {out_path}")
    print(f"Top 10 with md: {sum(1 for x in final if x['tier']=='top10' and x['has_md'])}/10")
    print(f"Top 10 with note_url: {sum(1 for x in final if x['tier']=='top10' and x['note_url'])}/10")
    print(f"Top 11-30 with md: {sum(1 for x in final if x['tier']=='top30' and x['has_md'])}/20")
    print(f"Top 11-30 with YT track: {sum(1 for x in final if x['tier']=='top30' and x['key_track_url'])}/20")
    print(f"Rest (31-100) with md: {sum(1 for x in final if x['tier']=='rest' and x['has_md'])}/70")
    print(f"Missing md ({len(missing_md)}):")
    for x in missing_md:
        print("  -", x)


if __name__ == "__main__":
    main()
