#!/usr/bin/env python3
import base64
import json
import re
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path("/home/mrkw/projects/best-albums/2026")
DATA_FILE = ROOT / "data" / "albums.json"
HEADER_IMG = Path("/home/mrkw/projects/YTM_PlayList/blog_drafts/261230_BreatheTheMusic_BestAlbums2026_Top100_header.jpg")
COOKIE_FILE = "/home/mrkw/projects/YTM_PlayList/note_cookie.txt"
PROFILE_DIR = "/home/mrkw/projects/YTM_PlayList/.note_profile"
SCR_TOP = "/home/mrkw/.gemini/antigravity/brain/28310789-b372-4acb-807c-0ad6ba955981/scratch/final_preview_top.png"
SCR_BODY = "/home/mrkw/.gemini/antigravity/brain/28310789-b372-4acb-807c-0ad6ba955981/scratch/final_preview_body.png"

TITLE = "【2026年総括】個人的ベストアルバムTop100"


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


def to_da_dearu(text: str) -> str:
    t = (text or "").strip()
    repls = [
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
        ("書き上げられました。", "書き上げられた。"),
        ("仕上がっています。", "仕上がっている。"),
        ("仕上がりです。", "仕上がりである。"),
        ("作品です。", "作品である。"),
        ("1枚です。", "1枚である。"),
        ("グループです。", "グループである。"),
        ("魅力です。", "魅力である。"),
        ("担当。", "担当した。"),
    ]
    for a, b in repls:
        t = t.replace(a, b)
    t = re.sub(r"です。", "である。", t)
    t = re.sub(r"ます。", "る。", t)
    return t


def focus_end(page):
    page.evaluate("""() => {
        const ed = document.querySelector(".ProseMirror");
        ed.focus();
        const last = ed.lastElementChild || ed;
        last.scrollIntoView({block: "end"});
        const r = document.createRange();
        r.selectNodeContents(last);
        r.collapse(false);
        const s = window.getSelection();
        s.removeAllRanges();
        s.addRange(r);
    }""")
    page.wait_for_timeout(60)


def ensure_empty_p_end(page):
    focus_end(page)
    state = page.evaluate("""() => {
        const ed = document.querySelector(".ProseMirror");
        const last = ed.lastElementChild;
        if (!last) return "ready";
        if (last.tagName === "P" && last.innerText.trim() === "" && !last.querySelector("img, iframe")) return "ready";
        if (last.tagName === "FIGURE") return "figure";
        return "other";
    }""")
    if state == "figure":
        page.keyboard.press("ArrowRight")
        page.wait_for_timeout(50)
        page.keyboard.press("Enter")
        page.wait_for_timeout(100)
    elif state == "other":
        page.keyboard.press("Enter")
        page.wait_for_timeout(80)


def paste_md(page, text: str):
    ensure_empty_p_end(page)
    page.evaluate("""(text) => {
        const dt = new DataTransfer();
        dt.setData("text/plain", text);
        const ev = new ClipboardEvent("paste", { clipboardData: dt, bubbles: true, cancelable: true });
        document.querySelector(".ProseMirror").dispatchEvent(ev);
    }""", text)
    page.wait_for_timeout(200)


def paste_image(page, img_path: Path):
    before = page.evaluate("""() => document.querySelectorAll(".ProseMirror img").length""")
    ensure_empty_p_end(page)
    # Remove empty <p> between last <h3> and this pasted image by deleting it via Backspace right before pasting if needed?
    # Note: pasting image directly INTO an empty <p> replaces that <p> with <figure>, so zero gap!
    b64 = base64.b64encode(img_path.read_bytes()).decode()
    page.evaluate("""([b64, fname]) => {
        const byteChars = atob(b64);
        const bytes = new Uint8Array(byteChars.length);
        for (let i = 0; i < byteChars.length; i++) bytes[i] = byteChars.charCodeAt(i);
        const file = new File([bytes], fname, { type: "image/jpeg" });
        const dt = new DataTransfer();
        dt.items.add(file);
        const ev = new ClipboardEvent("paste", { clipboardData: dt, bubbles: true, cancelable: true });
        document.querySelector(".ProseMirror").dispatchEvent(ev);
    }""", [b64, img_path.name])
    ok = False
    for _ in range(30):
        page.wait_for_timeout(350)
        if page.evaluate("""(before) => {
            const imgs = Array.from(document.querySelectorAll(".ProseMirror img"));
            return imgs.length > before && imgs.every(i => i.src && i.src.includes("assets.st-note.com"));
        }""", before):
            ok = True
            break
    # Press Enter once to exit <figure>/<figcaption> cleanly into a root <p>
    page.wait_for_timeout(120)
    page.keyboard.press("Enter")
    page.wait_for_timeout(100)
    return ok


def embed_youtube(page, yt_url: str):
    if not yt_url:
        return False
    before = page.evaluate("""() => document.querySelectorAll(".ProseMirror iframe, .ProseMirror figure[data-name]").length""")
    ensure_empty_p_end(page)
    page.evaluate("""(url) => {
        const dt = new DataTransfer();
        dt.setData("text/plain", url);
        const ev = new ClipboardEvent("paste", { clipboardData: dt, bubbles: true, cancelable: true });
        document.querySelector(".ProseMirror").dispatchEvent(ev);
    }""", yt_url)
    page.wait_for_timeout(180)
    page.keyboard.press("Enter")
    for _ in range(18):
        page.wait_for_timeout(350)
        if page.evaluate("""(before) => document.querySelectorAll(".ProseMirror iframe, .ProseMirror figure[data-name]").length > before""", before):
            return True
    return False


def main():
    items = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    top10 = [x for x in items if x["tier"] == "top10"]
    top30 = [x for x in items if x["tier"] == "top30"]
    rest = [x for x in items if x["tier"] == "rest"]

    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(
            user_data_dir=PROFILE_DIR,
            headless=True,
            viewport={"width": 1280, "height": 1100},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            args=["--disable-blink-features=AutomationControlled"],
        )
        ctx.grant_permissions(["clipboard-read", "clipboard-write"])
        ctx.add_cookies(parse_cookie_file())
        page = ctx.pages[0] if ctx.pages else ctx.new_page()

        print("Opening new note draft...", flush=True)
        page.goto("https://note.com/notes/new", wait_until="domcontentloaded")
        page.wait_for_timeout(4500)
        ai_cancel = page.query_selector('button:has-text("キャンセル")')
        if ai_cancel:
            ai_cancel.click()
            page.wait_for_timeout(400)

        # Title
        title_el = page.wait_for_selector("textarea", timeout=20000)
        title_el.click()
        title_el.fill(TITLE)
        page.wait_for_timeout(300)

        # Header image
        if HEADER_IMG.exists():
            try:
                header_btn = page.wait_for_selector('div[data-disabled="false"] button, button[data-id="ButtonIcon"].rounded-full', timeout=10000)
                header_btn.click()
                page.wait_for_timeout(800)
                upload_item = page.wait_for_selector('button:has-text("画像をアップロード")', timeout=5000)
                with page.expect_file_chooser() as fc_info:
                    upload_item.click()
                fc_info.value.set_files(str(HEADER_IMG))
                page.wait_for_timeout(3000)
                page.wait_for_selector('.ReactModalPortal button:has-text("保存")', timeout=10000).click()
                page.wait_for_timeout(2000)
                print("Header image uploaded", flush=True)
            except Exception as e:
                print("Header image warning:", e, flush=True)

        # Intro
        page.wait_for_selector(".ProseMirror", timeout=10000).click()
        page.wait_for_timeout(200)
        intro = "\n".join([
            "今年も多くの新しい音楽との出会いがあった。",
            "2026年によく聴いた個人的なベストアルバムを、100枚として記録しておく。",
            "すべてに厳密な順位をつけることは難しいため、構成は次の3つに分けた。",
            "- **Top 10**：順位確定。アーティスト／アルバム概要とおススメの1曲",
            "- **11〜30位**：Top 30圏内（順不同）",
            "- **31〜100位**：Top 100圏内（順不同・アルファベット順）",
            "---",
            "## Top 10（順位確定）",
        ])
        paste_md(page, intro)

        # Top 10
        for it in top10:
            paste_md(page, f"### #{it['rank']} {it['artist']}『{it['title']}』")
            ok_img = paste_image(page, ROOT / it["cover"])

            # Pure Markdown paste (bullet items convert [label](url) to REAL persistent clickable links!)
            lines = []
            meta = []
            if it.get("release_date"):
                meta.append(f"Release: {it['release_date']}")
            if it.get("genre"):
                meta.append(it["genre"])
            if meta:
                lines.append("- " + " / ".join(meta))
            if it.get("ytm_url"):
                lines.append(f"- Album: [{it['ytm_url']}]({it['ytm_url']})")
            nu = clean_note_url(it.get("note_url", ""))
            if nu:
                lines.append(f"- 個別記事: [{nu}]({nu})")
            if it.get("artist_overview"):
                lines.append(to_da_dearu(it["artist_overview"]))
            if it.get("album_overview"):
                lines.append(to_da_dearu(it["album_overview"]))
            if it.get("key_track_title"):
                lines.append(f"**おススメの1曲：『{it['key_track_title']}』**")
            paste_md(page, "\n".join(lines))

            ok_yt = embed_youtube(page, it.get("key_track_url", ""))
            print(f"[Top10 #{it['rank']:02d}] img={ok_img} yt={ok_yt} | {it['artist']}", flush=True)

        # Section 2: 11-30
        paste_md(page, "---\n## 11〜30位（順不同・Top 30圏内）")
        for idx, it in enumerate(top30, 11):
            paste_md(page, f"### {it['artist']}『{it['title']}』")
            ok_img = paste_image(page, ROOT / it["cover"])
            lines = []
            if it.get("genre"):
                lines.append(f"- {it['genre']}")
            if it.get("ytm_url"):
                lines.append(f"- Album: [{it['ytm_url']}]({it['ytm_url']})")
            nu = clean_note_url(it.get("note_url", ""))
            if nu:
                lines.append(f"- 個別記事: [{nu}]({nu})")
            if it.get("short_blurb"):
                lines.append(to_da_dearu(it["short_blurb"]))
            if it.get("key_track_title"):
                lines.append(f"**おススメの1曲：『{it['key_track_title']}』**")
            paste_md(page, "\n".join(lines))

            ok_yt = embed_youtube(page, it.get("key_track_url", ""))
            print(f"[Top30 #{idx:02d}] img={ok_img} yt={ok_yt} | {it['artist']}", flush=True)

        # Section 3: 31-100
        rest_lines = ["---", "## 31〜100位（順不同・アルファベット順）"]
        for it in rest:
            nu = clean_note_url(it.get("note_url", ""))
            label = f"{it['artist']}『{it['title']}』"
            rest_lines.append(f"- [{label}]({nu})" if nu else f"- {label}")
        rest_lines.append("---")
        rest_lines.append("こうして100枚を並べてみると、その年に自分がどのような温度や余白を求めていたかが静かに浮かび上がってくる。また来年も、良い音と出会える一年でありたい。")
        paste_md(page, "\n".join(rest_lines))

        # Remove ONLY empty <p> directly between <h3> and <figure> (if any exist)
        removed_gaps = 0
        for _ in range(40):
            did = page.evaluate("""() => {
                const ed = document.querySelector(".ProseMirror");
                for (const h of ed.querySelectorAll("h3")) {
                    const n = h.nextElementSibling;
                    if (n && n.tagName === "P" && n.innerText.trim() === "" && !n.querySelector("img, iframe")) {
                        const n2 = n.nextElementSibling;
                        if (n2 && n2.tagName === "FIGURE") {
                            const r = document.createRange();
                            r.selectNodeContents(n);
                            r.collapse(true);
                            const s = window.getSelection();
                            s.removeAllRanges();
                            s.addRange(r);
                            ed.focus();
                            return true;
                        }
                    }
                }
                return false;
            }""")
            if not did:
                break
            page.keyboard.press("Backspace")
            page.wait_for_timeout(60)
            removed_gaps += 1
        print("Removed H3->image gaps:", removed_gaps, flush=True)

        # Save draft
        page.wait_for_timeout(1500)
        page.wait_for_selector('button:has-text("下書き保存")', timeout=10000).click()
        page.wait_for_timeout(5500)
        edit_url = page.url

        # Open preview page and verify DOM + take 2 screenshots!
        preview_url = None
        more_btn = page.query_selector('button[aria-label="その他"], button:has-text("…")')
        if more_btn:
            more_btn.click()
            page.wait_for_timeout(800)
            with ctx.expect_page(timeout=10000) as new_page_info:
                page.click('button:has-text("プレビュー"), [role="menuitem"]:has-text("プレビュー")')
            pv = new_page_info.value
            pv.wait_for_load_state("domcontentloaded")
            pv.wait_for_timeout(4500)
            preview_url = pv.url
            pv_verify = pv.evaluate("""() => {
                const ytmLinks = Array.from(document.querySelectorAll("a")).filter(a => a.href && a.href.includes("music.youtube.com/browse/")).length;
                const noteLinks = Array.from(document.querySelectorAll("a")).filter(a => a.href && a.href.includes("note.com/breathe_music/n/")).length;
                const imgs = document.querySelectorAll("figure img").length;
                const embeds = document.querySelectorAll("iframe").length;
                const stars = (document.body.innerText.match(/\\*\\*/g) || []).length;
                const nonEmptyCaps = Array.from(document.querySelectorAll("figcaption")).filter(c => c.innerText.trim() !== "").length;
                let h3Gaps = 0;
                for (const h of document.querySelectorAll("h3")) {
                    const n = h.nextElementSibling;
                    if (n && n.tagName === "P" && n.innerText.trim() === "" && !n.querySelector("img, iframe")) h3Gaps++;
                }
                return { h3: document.querySelectorAll("h3").length, imgs, embeds, ytmLinks, noteLinks, stars, nonEmptyCaps, h3Gaps };
            }""")
            print("EDIT_URL:", edit_url, flush=True)
            print("PREVIEW_URL:", preview_url, flush=True)
            print("PREVIEW VERIFY:", pv_verify, flush=True)
            pv.evaluate("() => window.scrollTo(0, 420)")
            pv.wait_for_timeout(800)
            pv.screenshot(path=SCR_TOP)
            pv.evaluate("() => window.scrollTo(0, 1260)")
            pv.wait_for_timeout(800)
            pv.screenshot(path=SCR_BODY)
        ctx.close()


if __name__ == "__main__":
    main()
