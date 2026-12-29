#!/usr/bin/env python3
import io
import json
import re
import time
from pathlib import Path

import requests
from PIL import Image
from ytmusicapi import YTMusic

ROOT = Path("/home/mrkw/projects/best-albums-2026")
DATA_FILE = ROOT / "data" / "albums.json"
COVER_DIR = ROOT / "docs" / "images" / "covers"
COVER_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {"User-Agent": "Mozilla/5.0"}
SIZE = 540


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9\u3040-\u30ff\u4e00-\u9fff]+", "", s.lower())


def pick_largest_thumb(thumbs):
    if not thumbs:
        return ""
    best = max(thumbs, key=lambda t: (t.get("width", 0) or 0) * (t.get("height", 0) or 0))
    url = best.get("url", "")
    # Upgrade Google lh3 thumbnail size if possible
    if "lh3.googleusercontent.com" in url or "ytimg.com" in url:
        url = re.sub(r"=w\d+-h\d+[^?]*", "=w600-h600-l90-rj", url)
    return url


def download_and_save(url: str, out_path: Path) -> bool:
    try:
        r = requests.get(url, headers=HEADERS, timeout=15)
        r.raise_for_status()
        img = Image.open(io.BytesIO(r.content)).convert("RGB")
        w, h = img.size
        # Center-crop to square
        side = min(w, h)
        left = (w - side) // 2
        top = (h - side) // 2
        img = img.crop((left, top, left + side, top + side))
        img = img.resize((SIZE, SIZE), Image.Resampling.LANCZOS)
        img.save(out_path, "JPEG", quality=86, optimize=True)
        return True
    except Exception:
        return False


def try_itunes(artist: str, title: str):
    q = f"{artist} {title}"
    try:
        r = requests.get(
            "https://itunes.apple.com/search",
            params={"term": q, "entity": "album", "limit": 5},
            headers=HEADERS,
            timeout=12,
        )
        r.raise_for_status()
        results = r.json().get("results", [])
        nt = norm(title)
        na = norm(re.split(r"[,、]", artist)[0])
        for item in results:
            cn = norm(item.get("collectionName", ""))
            an = norm(item.get("artistName", ""))
            if (nt and (nt in cn or cn in nt)) and (na and (na in an or an in na)):
                art = item.get("artworkUrl100", "")
                if art:
                    return art.replace("100x100bb", "600x600bb")
        if results:
            art = results[0].get("artworkUrl100", "")
            if art:
                return art.replace("100x100bb", "600x600bb")
    except Exception:
        pass
    return ""


def main():
    items = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    ytm = YTMusic()
    ok = 0
    failed = []

    for idx, it in enumerate(items, 1):
        out_path = COVER_DIR / f"{it['slug']}.jpg"
        if out_path.exists() and out_path.stat().st_size > 2000:
            it["cover"] = f"images/covers/{it['slug']}.jpg"
            ok += 1
            continue

        thumb_url = ""
        # 1) Direct YTM browseId
        m = re.search(r"/browse/(MPREb_[A-Za-z0-9_-]+)", it.get("ytm_url") or "")
        if m:
            try:
                alb = ytm.get_album(m.group(1))
                thumb_url = pick_largest_thumb(alb.get("thumbnails", []))
            except Exception:
                pass

        # 2) YTM search fallback
        if not thumb_url:
            try:
                res = ytm.search(f"{it['artist']} {it['title']}", filter="albums", limit=5)
                nt = norm(it["title"])
                chosen = None
                for cand in res:
                    ct = norm(cand.get("title", ""))
                    if nt and (nt in ct or ct in nt):
                        chosen = cand
                        break
                if not chosen and res:
                    chosen = res[0]
                if chosen:
                    thumb_url = pick_largest_thumb(chosen.get("thumbnails", []))
                    if not it.get("ytm_url") and chosen.get("browseId"):
                        it["ytm_url"] = f"https://music.youtube.com/browse/{chosen['browseId']}"
            except Exception:
                pass

        saved = False
        if thumb_url:
            saved = download_and_save(thumb_url, out_path)

        # 3) iTunes Search fallback
        if not saved:
            itunes_url = try_itunes(it["artist"], it["title"])
            if itunes_url:
                saved = download_and_save(itunes_url, out_path)

        if saved:
            it["cover"] = f"images/covers/{it['slug']}.jpg"
            ok += 1
        else:
            failed.append(f"{it['id']}. {it['artist']}『{it['title']}』")

        if idx % 20 == 0 or idx == len(items):
            print(f"[{idx}/{len(items)}] ok={ok}, failed={len(failed)}", flush=True)
        time.sleep(0.08)

    DATA_FILE.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Done! Covers saved: {ok}/{len(items)}")
    if failed:
        print("Failed:")
        for f in failed:
            print("  -", f)


if __name__ == "__main__":
    main()
