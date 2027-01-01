#!/usr/bin/env python3
import json
import os
import re
from pathlib import Path
from playwright.sync_api import sync_playwright

EDIT_URL = "https://editor.note.com/notes/n5f0c60c12aa2/edit/"
COOKIE_FILE = "/home/mrkw/projects/YTM_PlayList/note_cookie.txt"
PROFILE_DIR = "/home/mrkw/projects/YTM_PlayList/.note_profile"
DATA_FILE = Path("/home/mrkw/projects/best-albums/2026/data/albums.json")


def parse_cookie_file():
    raw = open(COOKIE_FILE, encoding="utf-8").read().strip()
    out = []
    for item in raw.split(";"):
        item = item.strip()
        if "=" in item:
            n, v = item.split("=", 1)
            out.append({"name": n.strip(), "value": v.strip(), "domain": ".note.com", "path": "/"})
    return out


def clean_note_url(u: str) -> str:
    return re.sub(r"\?app_launch=false$", "", (u or "").strip())


def main():
    data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    top30_map = [
        {
            "artist": x["artist"],
            "title": x["title"],
            "note_url": clean_note_url(x.get("note_url", "")),
            "yt_url": (x.get("key_track_url") or "").strip(),
        }
        for x in data if x["tier"] == "top30"
    ]

    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(
            user_data_dir=PROFILE_DIR,
            headless=True,
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            args=["--disable-blink-features=AutomationControlled"],
        )
        ctx.grant_permissions(["clipboard-read", "clipboard-write"])
        ctx.add_cookies(parse_cookie_file())
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        page.goto(EDIT_URL, wait_until="domcontentloaded")
        page.wait_for_timeout(5000)

        # STEP 1: Strip glued "個別記事: https://note.com/breathe_music/n/..." from H3s / H2s
        cleaned_headings = page.evaluate("""() => {
            const ed = document.querySelector(".ProseMirror");
            const re = /^個別記事:\\s*https?:\\/\\/note\\.com\\/breathe_music\\/n\\/[a-z0-9]+\\s*/i;
            let count = 0;
            for (const h of ed.querySelectorAll("h2, h3")) {
                if (re.test(h.innerText)) {
                    const m = h.innerText.match(re);
                    const len = m[0].length;
                    const walker = document.createTreeWalker(h, NodeFilter.SHOW_TEXT);
                    let remaining = len;
                    let startNode = null, startOffset = 0, endNode = null, endOffset = 0;
                    let node;
                    while ((node = walker.nextNode())) {
                        if (!startNode) { startNode = node; startOffset = 0; }
                        if (node.textContent.length >= remaining) {
                            endNode = node;
                            endOffset = remaining;
                            break;
                        }
                        remaining -= node.textContent.length;
                    }
                    if (startNode && endNode) {
                        const range = document.createRange();
                        range.setStart(startNode, startOffset);
                        range.setEnd(endNode, endOffset);
                        const sel = window.getSelection();
                        sel.removeAllRanges();
                        sel.addRange(range);
                        ed.focus();
                        document.execCommand("delete");
                        sel.removeAllRanges();
                        count++;
                    }
                }
            }
            return count;
        }""")
        print(f"Step 1: Cleaned {cleaned_headings} glued headings", flush=True)

        # Check if Cindy's trailing "個別記事: ..." ended up in a <p> or <li>
        cindy_removed = page.evaluate("""() => {
            const ed = document.querySelector(".ProseMirror");
            const els = Array.from(ed.querySelectorAll("p, li")).filter(el => el.innerText.trim().startsWith("個別記事:") && el.innerText.includes("note.com/breathe_music/n/"));
            let removed = 0;
            for (const el of els) {
                const txt = el.innerText.trim();
                // Remove only if it's purely the leftover line
                if (/^個別記事:\\s*https?:\\/\\/note\\.com\\/breathe_music\\/n\\/[a-z0-9]+$/.test(txt)) {
                    const range = document.createRange();
                    range.selectNodeContents(el);
                    const sel = window.getSelection();
                    sel.removeAllRanges();
                    sel.addRange(range);
                    ed.focus();
                    document.execCommand("delete");
                    sel.removeAllRanges();
                    removed++;
                }
            }
            return removed;
        }""")
        print(f"Step 1b: Cleared {cindy_removed} stray 個別記事 lines", flush=True)

        # STEP 2: Process the 20 items in 11-30 in reverse order:
        #   - Add clean clickable "個別記事" link inside the album's first <li> (if note_url exists)
        #   - Pull inline YouTube URL out of "おススメの1曲" <li> and embed it as a YouTube player below the <ul>
        yt_embedded = 0
        note_added = 0
        for item in reversed(top30_map):
            title = item["title"]
            artist_first = item["artist"].split(",")[0].strip()
            note_url = item["note_url"]
            yt_url = item["yt_url"]

            # 2a. Remove inline YouTube URL from おススメの1曲 <li> if present
            had_inline_yt = page.evaluate("""([artistFirst, title]) => {
                const ed = document.querySelector(".ProseMirror");
                const h3 = Array.from(ed.querySelectorAll("h3")).find(el => el.innerText.includes(title) && el.innerText.includes(artistFirst));
                if (!h3) return null;
                let el = h3.nextElementSibling;
                let ul = null;
                for (let i = 0; i < 8 && el; i++) {
                    if (el.tagName === "H2" || el.tagName === "H3") break;
                    if (el.tagName === "UL") { ul = el; break; }
                    el = el.nextElementSibling;
                }
                if (!ul) return null;
                const ytLi = Array.from(ul.querySelectorAll("li")).find(li => /https?:\\/\\/(?:www\\.)?(?:youtube\\.com\\/watch\\?v=|youtu\\.be\\/)/.test(li.innerText));
                if (!ytLi) return null;
                const m = ytLi.innerText.match(/(https?:\\/\\/(?:www\\.)?(?:youtube\\.com\\/watch\\?v=|youtu\\.be\\/)[^\\s]+)/);
                if (!m) return null;
                const foundUrl = m[1];
                // Select the URL text (plus optional leading space) and delete it
                const walker = document.createTreeWalker(ytLi, NodeFilter.SHOW_TEXT);
                let node;
                while ((node = walker.nextNode())) {
                    const idx = node.textContent.indexOf(foundUrl);
                    if (idx >= 0) {
                        const start = idx > 0 && /\\s/.test(node.textContent[idx - 1]) ? idx - 1 : idx;
                        const range = document.createRange();
                        range.setStart(node, start);
                        range.setEnd(node, idx + foundUrl.length);
                        const sel = window.getSelection();
                        sel.removeAllRanges();
                        sel.addRange(range);
                        ed.focus();
                        document.execCommand("delete");
                        sel.removeAllRanges();
                        return foundUrl;
                    }
                }
                return null;
            }""", [artist_first, title])

            # 2b. Add clickable 個別記事 link right inside the album's first <li> (if note_url not already in this section)
            if note_url:
                added = page.evaluate("""([artistFirst, title, url]) => {
                    const ed = document.querySelector(".ProseMirror");
                    const h3 = Array.from(ed.querySelectorAll("h3")).find(el => el.innerText.includes(title) && el.innerText.includes(artistFirst));
                    if (!h3) return false;
                    // Check if URL already exists in this section
                    let el = h3.nextElementSibling;
                    let ul = null;
                    for (let i = 0; i < 8 && el; i++) {
                        if (el.tagName === "H2" || el.tagName === "H3") break;
                        if (el.innerHTML && el.innerHTML.includes(url)) return false;
                        if (el.tagName === "UL" && !ul) ul = el;
                        el = el.nextElementSibling;
                    }
                    if (!ul) return false;
                    const firstLi = ul.querySelector("li");
                    if (!firstLi) return false;
                    const range = document.createRange();
                    range.selectNodeContents(firstLi);
                    range.collapse(false);
                    const sel = window.getSelection();
                    sel.removeAllRanges();
                    sel.addRange(range);
                    ed.focus();
                    document.execCommand("insertText", false, " ／ ");
                    // Insert link label and link it
                    const label = "個別記事";
                    document.execCommand("insertText", false, label);
                    // Select the inserted label (last 4 chars)
                    const s = window.getSelection();
                    const node = s.anchorNode;
                    const off = s.anchorOffset;
                    if (node && off >= label.length) {
                        const lr = document.createRange();
                        lr.setStart(node, off - label.length);
                        lr.setEnd(node, off);
                        s.removeAllRanges();
                        s.addRange(lr);
                        document.execCommand("createLink", false, url);
                        s.removeAllRanges();
                    }
                    return true;
                }""", [artist_first, title, note_url])
                if added:
                    note_added += 1

            # 2c. Insert YouTube embed below the <ul> (using Enter after URL inside a fresh paragraph)
            embed_url = had_inline_yt or yt_url
            if embed_url and had_inline_yt:
                placed = page.evaluate("""([artistFirst, title]) => {
                    const ed = document.querySelector(".ProseMirror");
                    const h3 = Array.from(ed.querySelectorAll("h3")).find(el => el.innerText.includes(title) && el.innerText.includes(artistFirst));
                    if (!h3) return false;
                    let el = h3.nextElementSibling;
                    let ul = null;
                    for (let i = 0; i < 8 && el; i++) {
                        if (el.tagName === "H2" || el.tagName === "H3") break;
                        if (el.tagName === "UL") { ul = el; break; }
                        el = el.nextElementSibling;
                    }
                    if (!ul) return false;
                    const lis = ul.querySelectorAll("li");
                    const lastLi = lis[lis.length - 1];
                    lastLi.scrollIntoView({block: "center"});
                    const range = document.createRange();
                    range.selectNodeContents(lastLi);
                    range.collapse(false);
                    const sel = window.getSelection();
                    sel.removeAllRanges();
                    sel.addRange(range);
                    ed.focus();
                    return true;
                }""", [artist_first, title])
                if placed:
                    page.wait_for_timeout(120)
                    # Press Enter twice to exit <ul> into a new <p>
                    page.keyboard.press("Enter")
                    page.wait_for_timeout(120)
                    page.keyboard.press("Enter")
                    page.wait_for_timeout(150)
                    # Paste URL as plain text and press Enter to trigger note YouTube card embed
                    page.evaluate("""(url) => {
                        const dt = new DataTransfer();
                        dt.setData("text/plain", url);
                        const ev = new ClipboardEvent("paste", { clipboardData: dt, bubbles: true, cancelable: true });
                        document.querySelector(".ProseMirror").dispatchEvent(ev);
                    }""", embed_url)
                    page.wait_for_timeout(300)
                    page.keyboard.press("Enter")
                    page.wait_for_timeout(1800)
                    yt_embedded += 1
                    print(f"  [YT {yt_embedded:02d}] {artist_first}『{title}』", flush=True)

        print(f"Step 2 done: note_added={note_added}, yt_embedded={yt_embedded}", flush=True)

        # STEP 3: Remove consecutive / stray empty <p> lines inside the editor
        removed_empty = 0
        for _ in range(120):
            did = page.evaluate("""() => {
                const ed = document.querySelector(".ProseMirror");
                const empty = Array.from(ed.querySelectorAll(":scope > p")).find(p => p.innerText.trim() === "" && !p.querySelector("img, iframe"));
                if (!empty) return false;
                empty.scrollIntoView({block: "center"});
                const range = document.createRange();
                range.selectNodeContents(empty);
                range.collapse(true);
                const sel = window.getSelection();
                sel.removeAllRanges();
                sel.addRange(range);
                ed.focus();
                return true;
            }""")
            if not did:
                break
            page.keyboard.press("Backspace")
            page.wait_for_timeout(60)
            removed_empty += 1
        print(f"Step 3: Removed {removed_empty} empty paragraphs", flush=True)

        # Save draft
        page.wait_for_timeout(1500)
        page.wait_for_selector('button:has-text("下書き保存")', timeout=10000).click()
        page.wait_for_timeout(5500)

        # Reload and verify!
        page.goto(EDIT_URL, wait_until="domcontentloaded")
        page.wait_for_timeout(5000)
        verify = page.evaluate("""() => {
            const ed = document.querySelector(".ProseMirror");
            const h3s = Array.from(ed.querySelectorAll("h3")).map(h => h.innerText.trim());
            const badH3 = h3s.filter(t => t.includes("個別記事") || t.includes("http"));
            const imgs = ed.querySelectorAll("img").length;
            const embeds = ed.querySelectorAll("iframe, figure[data-name], .external-article-widget").length;
            const noteLinks = Array.from(ed.querySelectorAll("a")).filter(a => a.href && a.href.includes("note.com/breathe_music/n/")).length;
            const emptyP = Array.from(ed.querySelectorAll(":scope > p")).filter(p => p.innerText.trim() === "" && !p.querySelector("img, iframe")).length;
            return { imgs, h3Count: h3s.length, badH3Count: badH3.length, badH3, embeds, noteLinks, emptyP };
        }""")
        print("POST-RELOAD VERIFY:", verify, flush=True)
        ctx.close()


if __name__ == "__main__":
    main()
