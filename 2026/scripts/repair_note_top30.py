#!/usr/bin/env python3
import json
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
    top30 = [x for x in data if x["tier"] == "top30"]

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

        # 1. Restore exact H3 titles for indices 10..29 (Top 11-30)
        fixed_h = 0
        for offset, it in enumerate(top30):
            idx = 10 + offset
            expected = f"{it['artist']}『{it['title']}』"
            cur = page.evaluate("""(idx) => {
                const h = document.querySelectorAll(".ProseMirror h3")[idx];
                return h ? h.innerText.trim() : "";
            }""", idx)
            if cur != expected:
                page.evaluate("""([idx, expected]) => {
                    const ed = document.querySelector(".ProseMirror");
                    const h = document.querySelectorAll(".ProseMirror h3")[idx];
                    h.scrollIntoView({block: "center"});
                    const range = document.createRange();
                    range.selectNodeContents(h);
                    const sel = window.getSelection();
                    sel.removeAllRanges();
                    sel.addRange(range);
                    ed.focus();
                    document.execCommand("insertText", false, expected);
                    sel.removeAllRanges();
                }""", [idx, expected])
                fixed_h += 1
                print(f"  [H3 {idx}] '{cur}' -> '{expected}'", flush=True)
        print(f"Step 1: Restored {fixed_h} H3 titles", flush=True)

        # 2. For each of the 20 items in reverse order:
        #    - Add clickable 個別記事 link if note_url exists and not present yet
        #    - Move inline YouTube URL out of <li> and embed as YouTube player card below <ul>
        notes_added = 0
        yt_embedded = 0
        for offset in range(len(top30) - 1, -1, -1):
            it = top30[offset]
            idx = 10 + offset
            note_url = clean_note_url(it.get("note_url", ""))
            yt_url = (it.get("key_track_url") or "").strip()

            # Check section status
            st = page.evaluate("""([idx, noteUrl]) => {
                const h = document.querySelectorAll(".ProseMirror h3")[idx];
                if (!h) return null;
                let el = h.nextElementSibling;
                let hasEmbed = false;
                let hasNote = false;
                let inlineYt = null;
                let hasUl = false;
                for (let k = 0; k < 12 && el; k++) {
                    if (el.tagName === "H2" || el.tagName === "H3") break;
                    if (el.matches && el.matches("iframe, figure[data-name]")) hasEmbed = true;
                    if (el.querySelector && el.querySelector("iframe, figure[data-name]")) hasEmbed = true;
                    if (noteUrl && (el.innerHTML || "").includes(noteUrl)) hasNote = true;
                    if (el.tagName === "UL") hasUl = true;
                    if (!inlineYt && el.tagName === "UL") {
                        const m = (el.innerText || "").match(/(https?:\\/\\/(?:www\\.)?(?:youtube\\.com\\/watch\\?v=|youtu\\.be\\/)[^\\s]+)/);
                        if (m) inlineYt = m[1];
                    }
                    el = el.nextElementSibling;
                }
                return { hasEmbed, hasNote, inlineYt, hasUl };
            }""", [idx, note_url])

            if not st or not st["hasUl"]:
                continue

            # 2a. Remove inline YouTube URL from <li> if present
            if st["inlineYt"]:
                page.evaluate("""([idx, foundUrl]) => {
                    const ed = document.querySelector(".ProseMirror");
                    const h = document.querySelectorAll(".ProseMirror h3")[idx];
                    let el = h.nextElementSibling;
                    let ul = null;
                    for (let k = 0; k < 10 && el; k++) {
                        if (el.tagName === "H2" || el.tagName === "H3") break;
                        if (el.tagName === "UL") { ul = el; break; }
                        el = el.nextElementSibling;
                    }
                    if (!ul) return;
                    const ytLi = Array.from(ul.querySelectorAll("li")).find(li => li.innerText.includes(foundUrl));
                    if (!ytLi) return;
                    const walker = document.createTreeWalker(ytLi, NodeFilter.SHOW_TEXT);
                    let node;
                    while ((node = walker.nextNode())) {
                        const pos = node.textContent.indexOf(foundUrl);
                        if (pos >= 0) {
                            const start = pos > 0 && /\\s/.test(node.textContent[pos - 1]) ? pos - 1 : pos;
                            const range = document.createRange();
                            range.setStart(node, start);
                            range.setEnd(node, pos + foundUrl.length);
                            const sel = window.getSelection();
                            sel.removeAllRanges();
                            sel.addRange(range);
                            ed.focus();
                            document.execCommand("delete");
                            sel.removeAllRanges();
                            break;
                        }
                    }
                }""", [idx, st["inlineYt"]])

            # 2b. Add clickable 個別記事 link right inside first <li>
            if note_url and not st["hasNote"]:
                ok = page.evaluate("""([idx, url]) => {
                    const ed = document.querySelector(".ProseMirror");
                    const h = document.querySelectorAll(".ProseMirror h3")[idx];
                    let el = h.nextElementSibling;
                    let ul = null;
                    for (let k = 0; k < 10 && el; k++) {
                        if (el.tagName === "H2" || el.tagName === "H3") break;
                        if (el.tagName === "UL") { ul = el; break; }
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
                    document.execCommand("insertText", false, " ／ 個別記事");
                    const s = window.getSelection();
                    const node = s.anchorNode;
                    const off = s.anchorOffset;
                    const label = "個別記事";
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
                }""", [idx, note_url])
                if ok:
                    notes_added += 1

            # 2c. Embed YouTube player below <ul> if not already embedded
            target_yt = st["inlineYt"] or yt_url
            if target_yt and not st["hasEmbed"]:
                placed = page.evaluate("""(idx) => {
                    const ed = document.querySelector(".ProseMirror");
                    const h = document.querySelectorAll(".ProseMirror h3")[idx];
                    let el = h.nextElementSibling;
                    let ul = null;
                    for (let k = 0; k < 10 && el; k++) {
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
                }""", idx)
                if placed:
                    page.wait_for_timeout(120)
                    page.keyboard.press("Enter")
                    page.wait_for_timeout(120)
                    page.keyboard.press("Enter")
                    page.wait_for_timeout(150)
                    page.evaluate("""(url) => {
                        const dt = new DataTransfer();
                        dt.setData("text/plain", url);
                        const ev = new ClipboardEvent("paste", { clipboardData: dt, bubbles: true, cancelable: true });
                        document.querySelector(".ProseMirror").dispatchEvent(ev);
                    }""", target_yt)
                    page.wait_for_timeout(250)
                    page.keyboard.press("Enter")
                    page.wait_for_timeout(1800)
                    yt_embedded += 1
                    print(f"  [YT {yt_embedded:02d}] H3[{idx}] {it['artist']}『{it['title']}』", flush=True)

        print(f"Step 2 done: notes_added={notes_added}, yt_embedded={yt_embedded}", flush=True)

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
            const imgs = ed.querySelectorAll("img").length;
            const embeds = ed.querySelectorAll("iframe, figure[data-name], .external-article-widget").length;
            const noteLinks = Array.from(ed.querySelectorAll("a")).filter(a => a.href && a.href.includes("note.com/breathe_music/n/")).length;
            const inlineYt = (ed.innerText.match(/https?:\\/\\/(?:www\\.)?(?:youtube\\.com\\/watch\\?v=|youtu\\.be\\/)[^\\s]+/g) || []).length;
            return { imgs, h3Count: h3s.length, embeds, noteLinks, inlineYt, h3s: h3s.slice(10) };
        }""")
        print("POST-RELOAD VERIFY:", {k: v for k, v in verify.items() if k != "h3s"}, flush=True)
        for i, t in enumerate(verify["h3s"], 11):
            print(f"  {i:02d}: {t}", flush=True)
        ctx.close()


if __name__ == "__main__":
    main()
