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
SCREENSHOT_PATH = "/home/mrkw/.gemini/antigravity/brain/28310789-b372-4acb-807c-0ad6ba955981/scratch/note_preview_check.png"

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


def focus_root_end(page):
    """Ensure caret is at the very end of the document, NEVER inside a FIGCAPTION."""
    in_caption = page.evaluate("""() => {
        const ed = document.querySelector(".ProseMirror");
        ed.focus();
        const last = ed.lastElementChild;
        if (!last) return false;
        last.scrollIntoView({block: "end"});
        if (last.tagName === "FIGURE") {
            const cap = last.querySelector("figcaption");
            if (cap) {
                const r = document.createRange();
                r.selectNodeContents(cap);
                r.collapse(false);
                const s = window.getSelection();
                s.removeAllRanges();
                s.addRange(r);
                return true;
            }
        }
        const r = document.createRange();
        r.selectNodeContents(last);
        r.collapse(false);
        const s = window.getSelection();
        s.removeAllRanges();
        s.addRange(r);
        return false;
    }""")
    if in_caption:
        page.keyboard.press("Enter")
        page.wait_for_timeout(120)
        # Double-check we exited figcaption
        still_cap = page.evaluate("""() => {
            const s = window.getSelection();
            const n = s.anchorNode;
            const el = n && n.nodeType === 1 ? n : (n ? n.parentElement : null);
            return !!(el && el.closest && el.closest("figcaption"));
        }""")
        if still_cap:
            page.keyboard.press("ArrowDown")
            page.wait_for_timeout(80)
            page.keyboard.press("Enter")
            page.wait_for_timeout(100)


def ensure_fresh_paragraph(page):
    """Guaranteed empty direct-child <p> at the end of .ProseMirror (never figcaption)."""
    focus_root_end(page)
    info = page.evaluate("""() => {
        const ed = document.querySelector(".ProseMirror");
        const last = ed.lastElementChild;
        if (!last) return "empty";
        if (last.tagName === "P" && last.innerText.trim() === "" && !last.querySelector("img, iframe")) {
            return "ready";
        }
        if (last.tagName === "FIGURE") return "figure";
        return "other";
    }""")
    if info == "figure":
        page.keyboard.press("ArrowRight")
        page.wait_for_timeout(60)
        page.keyboard.press("Enter")
        page.wait_for_timeout(120)
        # Fallback: verify last element is now a P
        is_p = page.evaluate("""() => {
            const ed = document.querySelector(".ProseMirror");
            const last = ed.lastElementChild;
            return last && last.tagName === "P";
        }""")
        if not is_p:
            # Click slightly below the last figure inside the editor area
            box = page.evaluate("""() => {
                const last = document.querySelector(".ProseMirror").lastElementChild;
                const b = last.getBoundingClientRect();
                return { x: b.left + 40, y: b.bottom + 14 };
            }""")
            page.mouse.click(box["x"], box["y"])
            page.wait_for_timeout(100)
            page.keyboard.press("Enter")
            page.wait_for_timeout(100)
    elif info == "other":
        page.keyboard.press("Enter")
        page.wait_for_timeout(100)


def paste_markdown(page, text: str):
    ensure_fresh_paragraph(page)
    page.evaluate("""(text) => {
        const dt = new DataTransfer();
        dt.setData("text/plain", text);
        const ev = new ClipboardEvent("paste", { clipboardData: dt, bubbles: true, cancelable: true });
        document.querySelector(".ProseMirror").dispatchEvent(ev);
    }""", text)
    page.wait_for_timeout(240)


def type_line(page, text: str, bold: bool = False):
    ensure_fresh_paragraph(page)
    if bold:
        page.keyboard.press("Control+b")
        page.wait_for_timeout(40)
    page.keyboard.insert_text(text)
    if bold:
        page.wait_for_timeout(40)
        page.keyboard.press("Control+b")
    page.wait_for_timeout(80)


def paste_image(page, img_path: Path):
    before = page.evaluate("""() => document.querySelectorAll(".ProseMirror img").length""")
    ensure_fresh_paragraph(page)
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
    # Explicitly exit figure/figcaption into a fresh root <p>!
    page.wait_for_timeout(150)
    page.keyboard.press("Enter")
    page.wait_for_timeout(120)
    return ok


def embed_youtube(page, yt_url: str):
    if not yt_url:
        return False
    before = page.evaluate("""() => document.querySelectorAll(".ProseMirror iframe, .ProseMirror figure[data-name]").length""")
    ensure_fresh_paragraph(page)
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
            viewport={"width": 1280, "height": 900},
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
                crop_save = page.wait_for_selector('.ReactModalPortal button:has-text("保存")', timeout=10000)
                crop_save.click()
                page.wait_for_timeout(2000)
                print("Header image uploaded", flush=True)
            except Exception as e:
                print("Header image warning:", e, flush=True)

        # Intro
        page.wait_for_selector(".ProseMirror", timeout=10000).click()
        page.wait_for_timeout(250)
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
        paste_markdown(page, intro)

        # Top 10
        for it in top10:
            paste_markdown(page, f"### #{it['rank']} {it['artist']}『{it['title']}』")
            ok_img = paste_image(page, ROOT / it["cover"])

            meta_line = []
            if it.get("release_date"):
                meta_line.append(f"Release: {it['release_date']}")
            if it.get("genre"):
                meta_line.append(it["genre"])
            if meta_line:
                type_line(page, " / ".join(meta_line))
            if it.get("ytm_url"):
                type_line(page, f"Album: {it['ytm_url']}")
            nu = clean_note_url(it.get("note_url", ""))
            if nu:
                type_line(page, f"個別記事: {nu}")
            if it.get("artist_overview"):
                type_line(page, to_da_dearu(it["artist_overview"]))
            if it.get("album_overview"):
                type_line(page, to_da_dearu(it["album_overview"]))
            if it.get("key_track_title"):
                type_line(page, f"おススメの1曲：『{it['key_track_title']}』", bold=True)
            ok_yt = embed_youtube(page, it.get("key_track_url", ""))
            print(f"[Top10 #{it['rank']:02d}] img={ok_img} yt={ok_yt} | {it['artist']}", flush=True)

        # Section 2: 11-30
        paste_markdown(page, "---\n## 11〜30位（順不同・Top 30圏内）")
        for idx, it in enumerate(top30, 11):
            paste_markdown(page, f"### {it['artist']}『{it['title']}』")
            ok_img = paste_image(page, ROOT / it["cover"])
            if it.get("genre"):
                type_line(page, it["genre"])
            if it.get("ytm_url"):
                type_line(page, f"Album: {it['ytm_url']}")
            nu = clean_note_url(it.get("note_url", ""))
            if nu:
                type_line(page, f"個別記事: {nu}")
            if it.get("short_blurb"):
                type_line(page, to_da_dearu(it["short_blurb"]))
            if it.get("key_track_title"):
                type_line(page, f"おススメの1曲：『{it['key_track_title']}』", bold=True)
            ok_yt = embed_youtube(page, it.get("key_track_url", ""))
            print(f"[Top30 #{idx:02d}] img={ok_img} yt={ok_yt} | {it['artist']}", flush=True)

        # Section 3: 31-100
        rest_lines = [
            "---",
            "## 31〜100位（順不同・アルファベット順）",
        ]
        for it in rest:
            nu = clean_note_url(it.get("note_url", ""))
            label = f"{it['artist']}『{it['title']}』"
            rest_lines.append(f"- [{label}]({nu})" if nu else f"- {label}")
        rest_lines.append("---")
        rest_lines.append("こうして100枚を並べてみると、その年に自分がどのような温度や余白を求めていたかが静かに浮かび上がってくる。また来年も、良い音と出会える一年でありたい。")
        paste_markdown(page, "\n".join(rest_lines))

        # Save draft
        page.wait_for_timeout(1500)
        page.wait_for_selector('button:has-text("下書き保存")', timeout=10000).click()
        page.wait_for_timeout(5500)
        edit_url = page.url

        # Reload and verify!
        page.goto(edit_url, wait_until="domcontentloaded")
        page.wait_for_timeout(5000)
        verify = page.evaluate("""() => {
            const ed = document.querySelector(".ProseMirror");
            const nonEmptyCaptions = Array.from(ed.querySelectorAll("figcaption")).filter(c => c.innerText.trim() !== "").length;
            const stars = (ed.innerText.match(/\\*\\*/g) || []).length;
            return {
                title: (document.querySelector("textarea") || {}).value || "",
                h2: ed.querySelectorAll("h2").length,
                h3: ed.querySelectorAll("h3").length,
                imgs: Array.from(ed.querySelectorAll("img")).filter(i => i.src && i.src.includes("assets.st-note.com")).length,
                embeds: ed.querySelectorAll("iframe, figure[data-name]").length,
                nonEmptyCaptions,
                leftoverStars: stars,
                noteHref: Array.from(ed.querySelectorAll("a")).filter(a => a.href && a.href.includes("note.com/breathe_music/n/")).length,
                noteText: (ed.innerText.match(/https:\\/\\/note\\.com\\/breathe_music\\/n\\/[a-z0-9]+/g) || []).length,
                ytmText: (ed.innerText.match(/https:\\/\\/music\\.youtube\\.com\\/browse\\/MPREb_[A-Za-z0-9_-]+/g) || []).length,
                badLinks: Array.from(ed.querySelectorAll("a")).filter(a => /vercel|github/.test(a.href || "")).length,
            };
        }""")
        print("EDIT_URL:", edit_url, flush=True)
        print("POST-RELOAD VERIFY:", verify, flush=True)

        # Open preview URL & take screenshot so we visually verify it!
        preview_url = None
        try:
            more_btn = page.query_selector('button[aria-label="その他"], button:has-text("…")')
            if more_btn:
                more_btn.click()
                page.wait_for_timeout(800)
                with ctx.expect_page(timeout=10000) as new_page_info:
                    page.click('button:has-text("プレビュー"), [role="menuitem"]:has-text("プレビュー")')
                pv = new_page_info.value
                pv.wait_for_load_state("domcontentloaded")
                pv.wait_for_timeout(3500)
                preview_url = pv.url
                # Scroll down slightly to show Top 10 #1 cover + body text + YouTube player
                pv.evaluate("() => window.scrollTo(0, 750)")
                pv.wait_for_timeout(1200)
                Path(SCREENSHOT_PATH).parent.mkdir(parents=True, exist_ok=True)
                pv.screenshot(path=SCREENSHOT_PATH)
                print("SCREENSHOT:", SCREENSHOT_PATH, flush=True)
        except Exception as e:
            print("Preview note:", e, flush=True)
        print("PREVIEW_URL:", preview_url, flush=True)
        ctx.close()


if __name__ == "__main__":
    main()
