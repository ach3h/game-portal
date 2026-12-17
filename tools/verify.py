"""Headless verification of the portal (desktop 1440x900 + mobile 390x844).
Usage: python tools/verify.py [url] [--shots] [--tmp-shots] [--shot-dir DIR] [--shot-tag TAG] [--shot-prefix P]
  uses system /usr/bin/google-chrome
Default url: https://achlab.top/
--shots      write previews/portal-{desktop,mobile}*.png
--tmp-shots  write <shot-dir>/<prefix>-<tag>-{desktop,mobile}[-detail|-lightbox|-skydash-detail|-skydash-lightbox].png
             (default shot-dir /tmp, prefix "portal-autorace", tag "local")
"""
import json, sys, time
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright

AR_VER, AR_N = "v2.1", 7   # 圈速狂飙 v2.1：版本 + 截图张数（3 张养成 + 4 张局内）
SD_VER, SD_N = "v0.1.0", 4  # 天空冲刺 Sky Dash v0.1.0：版本 + 截图张数
MV_VER, MV_N = "Batch 01–14 · 139只", 4  # 废土锈蚀机械怪物 · 角色预览：版本 + 截图张数
MV_RANGE, MV_COUNT = "c000–c138", "139 只"  # 卡片简介里的编号范围与只数
GB_VER, GB_N = "Demo · 32 种怪物", 4  # 废土怪物 · 宏大战场演示：版本 + 截图张数
IDS = ["mecha", "pink-siren", "racing", "magic", "autorace", "skydash", "monsters", "grand-battle"]
TOTAL_SHOTS = 4 + 4 + 4 + 4 + AR_N + SD_N + MV_N + GB_N
SAVE = "--shots" in sys.argv
SAVE_TMP = "--tmp-shots" in sys.argv
def _opt(flag, default):
    if flag in sys.argv:
        i = sys.argv.index(flag); v = sys.argv[i + 1]; del sys.argv[i:i + 2]; return v
    return default
SHOT_DIR = _opt("--shot-dir", "/tmp").rstrip("/")
SHOT_TAG = _opt("--shot-tag", "local")
SHOT_PREFIX = _opt("--shot-prefix", "portal-autorace")
SHOT = lambda name, suffix="": f"{SHOT_DIR}/{SHOT_PREFIX}-{SHOT_TAG}-{name}{suffix}.png"
args = [a for a in sys.argv[1:] if a not in ("--shots", "--tmp-shots")]
URL = args[0] if args else "https://achlab.top/"
host = urlparse(URL).hostname or ""
is_pages = host.endswith("github.io")
VIEWS = {"desktop": dict(viewport={"width": 1440, "height": 900}, device_scale_factor=1),
         "mobile": dict(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True,
                        user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")}
report, ok = {}, True

def check_imgs(pg):
    return pg.evaluate("""() => [...document.images].map(i => ({src: i.currentSrc || i.src, ok: i.complete && i.naturalWidth > 0}))""")

with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome")
    for name, opts in VIEWS.items():
        ctx = b.new_context(**opts)
        pg = ctx.new_page()
        cons, perr, bad = [], [], []
        pg.on("console", lambda m: cons.append(m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: perr.append(str(e)))
        pg.on("response", lambda r: bad.append(f"{r.status} {r.url}") if r.status >= 400 else None)
        pg.goto(URL, wait_until="networkidle")
        pg.wait_for_selector(".card")
        # force lazy thumbs to load
        pg.evaluate("document.querySelectorAll('img[loading=lazy]').forEach(i => i.loading = 'eager')")
        pg.evaluate("window.scrollTo(0, document.body.scrollHeight)"); time.sleep(1.0)
        pg.evaluate("window.scrollTo(0, 0)"); time.sleep(0.5)
        pg.wait_for_function("[...document.images].every(i => i.complete)", timeout=20000)
        imgs = check_imgs(pg)
        r = {"cards": pg.locator(".card").count(),
             "secure": pg.evaluate("window.isSecureContext"),
             "hostMode": pg.evaluate("window.PORTAL.hostMode"),
             "hero": pg.inner_text("#heroMeta"),
             "ids": pg.evaluate("[...document.querySelectorAll('.card')].map(c => c.dataset.game)"),
             "imgs_total": len(imgs), "imgs_broken": [i["src"] for i in imgs if not i["ok"]]}
        r["play_hrefs"] = pg.evaluate("Object.fromEntries([...document.querySelectorAll('.card [data-play]')].map(a => [a.dataset.play, a.getAttribute('href')]))")
        r["pink_warn_on_card"] = pg.locator('.card [data-secure-warn="pink-siren"]').count() > 0
        r["magic_version"] = pg.locator('.card[data-game="magic"] .ver').inner_text() if pg.locator('.card[data-game="magic"]').count() else ""
        r["autorace_version"] = pg.locator('.card[data-game="autorace"] .ver').inner_text() if pg.locator('.card[data-game="autorace"]').count() else ""
        # layout: 5th (portrait) card spans the full row on desktop; single column on mobile; phones uncropped
        r["layout"] = pg.evaluate("""() => {
          const grid = document.getElementById('gameGrid').getBoundingClientRect();
          const cards = [...document.querySelectorAll('.card')].map(c => { const b = c.getBoundingClientRect(); return {id: c.dataset.game, w: Math.round(b.width), x: Math.round(b.left - grid.left), y: Math.round(b.top - grid.top), h: Math.round(b.height), cls: c.className}; });
          const ar = document.querySelector('.card[data-game="autorace"]');
          const phones = [...ar.querySelectorAll('.phone')].filter(p => getComputedStyle(p).display !== 'none').map(p => { const b = p.getBoundingClientRect(); return {w: Math.round(b.width), h: Math.round(b.height), ok: p.complete && p.naturalWidth > 0}; });
          const cover = ar.querySelector('.card-cover').getBoundingClientRect();
          const inside = [...ar.querySelectorAll('.phone')].filter(p => getComputedStyle(p).display !== 'none').every(p => { const b = p.getBoundingClientRect(); return b.left >= cover.left - 1 && b.right <= cover.right + 1 && b.top >= cover.top - 1 && b.bottom <= cover.bottom + 1; });
          // landscape logo cover (圈速狂飙 Logo A): loaded, 16:9, drawn uncropped (object-fit: contain) inside the cover box
          const art = ar.querySelector('.cover-art');
          const cover_art = art ? {ok: art.complete && art.naturalWidth > 0, ratio: +(art.naturalWidth / art.naturalHeight).toFixed(3),
                                   fit: getComputedStyle(art).objectFit, box_w: Math.round(cover.width), box_h: Math.round(cover.height), src: art.getAttribute('src')} : null;
          // placeholder English name / old name must not be visible anywhere on the page
          const txt = document.body.innerText;
          return {grid_w: Math.round(grid.width), cards, phones, phones_inside_cover: inside, cover_art,
                  lap_rush_visible: /lap ?rush/i.test(txt), old_name_visible: txt.includes('自动赛车肉鸽') || /auto ?rac(e|ing)/i.test(txt)};
        }""")
        if SAVE:
            pg.screenshot(path=f"previews/portal-{name}.png", full_page=False)
            pg.screenshot(path=f"previews/portal-{name}-full.png", full_page=True)
        if SAVE_TMP and name in ("desktop", "mobile"):
            # full page: desktop shows the 2+2+1(full-row) grid, mobile the stacked single column
            pg.screenshot(path=SHOT(name), full_page=True)
        # lightbox: open first thumb of mecha, next, prev via keyboard (desktop) / buttons
        pg.locator('.card[data-game="mecha"] .thumbs button').nth(1).click()
        pg.wait_for_selector("#lightbox:not([hidden])")
        pg.wait_for_function("document.getElementById('lbImg').complete && document.getElementById('lbImg').naturalWidth > 0")
        idx1 = pg.inner_text("#lbIndex")
        pg.locator("[data-lb-next]").click(); time.sleep(0.3)
        idx2 = pg.inner_text("#lbIndex")
        pg.keyboard.press("ArrowLeft"); time.sleep(0.2)
        idx3 = pg.inner_text("#lbIndex")
        pg.wait_for_function("document.getElementById('lbImg').complete && document.getElementById('lbImg').naturalWidth > 0")
        if SAVE: pg.screenshot(path=f"previews/portal-{name}-lightbox.png")
        pg.keyboard.press("Escape"); time.sleep(0.2)
        r["lightbox"] = {"open_index": idx1, "after_next": idx2, "after_left": idx3, "closed": pg.locator("#lightbox").is_hidden()}
        # detail for pink-siren
        pg.locator('.card[data-game="pink-siren"] .card-actions [data-detail]').click()
        pg.wait_for_selector("#detail:not([hidden])")
        pg.wait_for_function("document.getElementById('detailMainImg').complete && document.getElementById('detailMainImg').naturalWidth > 0")
        pg.locator(".detail-strip button").nth(2).click(); time.sleep(0.4)
        r["detail"] = {"title": pg.inner_text("#detailTitle").split("\n")[0],
                       "strip_current": pg.evaluate("[...document.querySelectorAll('.detail-strip button')].findIndex(b => b.getAttribute('aria-current') === 'true')"),
                       "main_src": pg.get_attribute("#detailMainImg", "src"),
                       "warn": pg.locator('#detail [data-secure-warn]').count() > 0,
                       "play_href": pg.get_attribute("#detail [data-play]", "href"),
                       "hash": pg.evaluate("location.hash")}
        if SAVE: pg.screenshot(path=f"previews/portal-{name}-detail-pink-siren.png")
        pg.locator("#detail .modal-close").click(); time.sleep(0.2)
        r["detail"]["closed"] = pg.locator("#detail").is_hidden()
        # magic: detail strip cycling + lightbox zoom
        pg.locator('.card[data-game="magic"] .card-actions [data-detail]').click()
        pg.wait_for_selector("#detail:not([hidden])")
        pg.wait_for_function("document.getElementById('detailMainImg').complete && document.getElementById('detailMainImg').naturalWidth > 0")
        magic_srcs, magic_ok = [], []
        for i in range(4):
            pg.locator(".detail-strip button").nth(i).click(); time.sleep(0.35)
            pg.wait_for_function("document.getElementById('detailMainImg').complete && document.getElementById('detailMainImg').naturalWidth > 0")
            magic_srcs.append(pg.get_attribute("#detailMainImg", "src"))
            magic_ok.append(pg.evaluate("() => { const i = document.getElementById('detailMainImg'); return i.complete && i.naturalWidth > 0; }"))
        r["magic_detail"] = {
            "title": pg.inner_text("#detailTitle").split("\n")[0],
            "version": pg.evaluate("([...document.querySelectorAll('#detail .pill')].find(p => p.textContent.includes('版本')) || {}).textContent || ''"),
            "play_href": pg.get_attribute("#detail [data-play]", "href"),
            "strip_count": pg.locator(".detail-strip button").count(),
            "srcs": magic_srcs,
            "imgs_ok": all(magic_ok),
            "unique_srcs": len(set(magic_srcs)) == 4,
        }
        # lightbox from last strip (index 3), next wraps to 1, prev back
        pg.locator(".detail-main").click()
        pg.wait_for_selector("#lightbox:not([hidden])")
        pg.wait_for_function("document.getElementById('lbImg').complete && document.getElementById('lbImg').naturalWidth > 0")
        m_idx1 = pg.inner_text("#lbIndex")
        pg.locator("[data-lb-next]").click(); time.sleep(0.3)
        pg.wait_for_function("document.getElementById('lbImg').complete && document.getElementById('lbImg').naturalWidth > 0")
        m_idx2 = pg.inner_text("#lbIndex")
        pg.locator("[data-lb-prev]").click(); time.sleep(0.3)
        pg.wait_for_function("document.getElementById('lbImg').complete && document.getElementById('lbImg').naturalWidth > 0")
        m_idx3 = pg.inner_text("#lbIndex")
        pg.keyboard.press("Escape"); time.sleep(0.2)
        r["magic_lightbox"] = {"open_index": m_idx1, "after_next": m_idx2, "after_prev": m_idx3,
                               "closed": pg.locator("#lightbox").is_hidden()}
        pg.locator("#detail .modal-close").click(); time.sleep(0.2)
        r["magic_detail"]["closed"] = pg.locator("#detail").is_hidden()
        # autorace (portrait): detail strip cycling + lightbox zoom + links
        pg.locator('.card[data-game="autorace"] .card-actions [data-detail]').click()
        pg.wait_for_selector("#detail:not([hidden])")
        pg.wait_for_function("document.getElementById('detailMainImg').complete && document.getElementById('detailMainImg').naturalWidth > 0")
        ar_srcs, ar_ok = [], []
        for i in range(AR_N):
            pg.locator(".detail-strip button").nth(i).click(); time.sleep(0.35)
            pg.wait_for_function("document.getElementById('detailMainImg').complete && document.getElementById('detailMainImg').naturalWidth > 0")
            ar_srcs.append(pg.get_attribute("#detailMainImg", "src"))
            ar_ok.append(pg.evaluate("() => { const i = document.getElementById('detailMainImg'); return i.complete && i.naturalWidth > 0; }"))
        r["autorace_detail"] = {
            "title": pg.inner_text("#detailTitle").split("\n")[0],
            "version": pg.evaluate("([...document.querySelectorAll('#detail .pill')].find(p => p.textContent.includes('版本')) || {}).textContent || ''"),
            "play_href": pg.get_attribute("#detail [data-play]", "href"),
            "strip_count": pg.locator(".detail-strip button").count(),
            "srcs": ar_srcs, "imgs_ok": all(ar_ok), "unique_srcs": len(set(ar_srcs)) == AR_N,
            "portrait_panel": pg.evaluate("document.querySelector('#detail .modal-panel').classList.contains('is-portrait')"),
            "links": pg.evaluate("[...document.querySelectorAll('#detail .detail-actions a')].map(a => a.textContent.trim() + ' -> ' + a.getAttribute('href'))"),
            "has_touch_table": pg.locator("#detail .controls .ctl-table").count() == 2,
            "detail_cover_ok": pg.evaluate("(() => { const i = document.querySelector('#detail .detail-cover'); return !!i && i.complete && i.naturalWidth > 0; })()"),
            "lap_rush_visible": pg.evaluate("/lap\\s*rush/i.test(document.getElementById('detail').innerText)"),
        }
        if SAVE_TMP: pg.screenshot(path=SHOT(name, "-detail"))
        pg.locator(".detail-main").click()
        pg.wait_for_selector("#lightbox:not([hidden])")
        pg.wait_for_function("document.getElementById('lbImg').complete && document.getElementById('lbImg').naturalWidth > 0")
        a_idx1 = pg.inner_text("#lbIndex")
        pg.locator("[data-lb-next]").click(); time.sleep(0.3)
        pg.wait_for_function("document.getElementById('lbImg').complete && document.getElementById('lbImg').naturalWidth > 0")
        a_idx2 = pg.inner_text("#lbIndex")
        pg.locator("[data-lb-prev]").click(); time.sleep(0.3)
        a_idx3 = pg.inner_text("#lbIndex")
        if SAVE_TMP: pg.screenshot(path=SHOT(name, "-lightbox"))
        pg.keyboard.press("Escape"); time.sleep(0.2)
        r["autorace_lightbox"] = {"open_index": a_idx1, "after_next": a_idx2, "after_prev": a_idx3, "closed": pg.locator("#lightbox").is_hidden()}
        pg.locator("#detail .modal-close").click(); time.sleep(0.2)
        r["autorace_detail"]["closed"] = pg.locator("#detail").is_hidden()
        # card thumbs → lightbox (2nd thumb)
        pg.locator('.card[data-game="autorace"] .thumbs button').nth(1).click()
        pg.wait_for_selector("#lightbox:not([hidden])")
        r["autorace_lightbox"]["thumb_open"] = pg.inner_text("#lbIndex")
        pg.keyboard.press("Escape"); time.sleep(0.2)
        # skydash (landscape, 6th card): detail strip cycling + lightbox + links
        pg.locator('.card[data-game="skydash"] .card-actions [data-detail]').click()
        pg.wait_for_selector("#detail:not([hidden])")
        pg.wait_for_function("document.getElementById('detailMainImg').complete && document.getElementById('detailMainImg').naturalWidth > 0")
        sd_srcs, sd_ok = [], []
        for i in range(SD_N):
            pg.locator(".detail-strip button").nth(i).click(); time.sleep(0.35)
            pg.wait_for_function("document.getElementById('detailMainImg').complete && document.getElementById('detailMainImg').naturalWidth > 0")
            sd_srcs.append(pg.get_attribute("#detailMainImg", "src"))
            sd_ok.append(pg.evaluate("() => { const i = document.getElementById('detailMainImg'); return i.complete && i.naturalWidth > 0; }"))
        r["skydash_detail"] = {
            "title": pg.inner_text("#detailTitle").split("\n")[0],
            "version": pg.evaluate("([...document.querySelectorAll('#detail .pill')].find(p => p.textContent.includes('版本')) || {}).textContent || ''"),
            "play_href": pg.get_attribute("#detail [data-play]", "href"),
            "strip_count": pg.locator(".detail-strip button").count(),
            "srcs": sd_srcs, "imgs_ok": all(sd_ok), "unique_srcs": len(set(sd_srcs)) == SD_N,
            "portrait_panel": pg.evaluate("document.querySelector('#detail .modal-panel').classList.contains('is-portrait')"),
            "links": pg.evaluate("[...document.querySelectorAll('#detail .detail-actions a')].map(a => a.textContent.trim() + ' -> ' + a.getAttribute('href'))"),
            "has_touch_table": pg.locator("#detail .controls .ctl-table").count() == 2,
        }
        if SAVE_TMP: pg.screenshot(path=SHOT(name, "-skydash-detail"))
        pg.locator(".detail-main").click()
        pg.wait_for_selector("#lightbox:not([hidden])")
        pg.wait_for_function("document.getElementById('lbImg').complete && document.getElementById('lbImg').naturalWidth > 0")
        s_idx1 = pg.inner_text("#lbIndex")
        pg.locator("[data-lb-next]").click(); time.sleep(0.3)
        pg.wait_for_function("document.getElementById('lbImg').complete && document.getElementById('lbImg').naturalWidth > 0")
        s_idx2 = pg.inner_text("#lbIndex")
        pg.locator("[data-lb-prev]").click(); time.sleep(0.3)
        s_idx3 = pg.inner_text("#lbIndex")
        if SAVE_TMP: pg.screenshot(path=SHOT(name, "-skydash-lightbox"))
        pg.keyboard.press("Escape"); time.sleep(0.2)
        r["skydash_lightbox"] = {"open_index": s_idx1, "after_next": s_idx2, "after_prev": s_idx3, "closed": pg.locator("#lightbox").is_hidden()}
        pg.locator("#detail .modal-close").click(); time.sleep(0.2)
        r["skydash_detail"]["closed"] = pg.locator("#detail").is_hidden()
        pg.locator('.card[data-game="skydash"] .thumbs button').nth(1).click()
        pg.wait_for_selector("#lightbox:not([hidden])")
        r["skydash_lightbox"]["thumb_open"] = pg.inner_text("#lbIndex")
        pg.keyboard.press("Escape"); time.sleep(0.2)
        r["skydash_card"] = pg.evaluate("""() => { const c = document.querySelector('.card[data-game="skydash"]'); const img = c.querySelector('.card-cover img');
          return {cls: c.className, accent2: getComputedStyle(c).getPropertyValue('--accent2').trim(), ver: c.querySelector('.ver').textContent,
                  cover_ok: img.complete && img.naturalWidth > 0, cover_src: img.getAttribute('src'), thumbs: c.querySelectorAll('.thumbs img').length}; }""")
        # monsters (7th card, odd -> spans the full row on desktop): detail strip + links + card
        pg.locator('.card[data-game="monsters"] .card-actions [data-detail]').click()
        pg.wait_for_selector("#detail:not([hidden])")
        pg.wait_for_function("document.getElementById('detailMainImg').complete && document.getElementById('detailMainImg').naturalWidth > 0")
        mv_srcs, mv_ok = [], []
        for i in range(MV_N):
            pg.locator(".detail-strip button").nth(i).click(); time.sleep(0.35)
            pg.wait_for_function("document.getElementById('detailMainImg').complete && document.getElementById('detailMainImg').naturalWidth > 0")
            mv_srcs.append(pg.get_attribute("#detailMainImg", "src"))
            mv_ok.append(pg.evaluate("() => { const i = document.getElementById('detailMainImg'); return i.complete && i.naturalWidth > 0; }"))
        r["monsters_detail"] = {
            "title": pg.inner_text("#detailTitle").split("\n")[0],
            "version": pg.evaluate("([...document.querySelectorAll('#detail .pill')].find(p => p.textContent.includes('版本')) || {}).textContent || ''"),
            "play_href": pg.get_attribute("#detail [data-play]", "href"),
            "strip_count": pg.locator(".detail-strip button").count(),
            "srcs": mv_srcs, "imgs_ok": all(mv_ok), "unique_srcs": len(set(mv_srcs)) == MV_N,
            "links": pg.evaluate("[...document.querySelectorAll('#detail .detail-actions a')].map(a => a.textContent.trim() + ' -> ' + a.getAttribute('href'))"),
        }
        if SAVE_TMP: pg.screenshot(path=SHOT(name, "-monsters-detail"))
        pg.locator("#detail .modal-close").click(); time.sleep(0.2)
        r["monsters_detail"]["closed"] = pg.locator("#detail").is_hidden()
        r["monsters_card"] = pg.evaluate("""() => { const c = document.querySelector('.card[data-game="monsters"]'); const img = c.querySelector('.card-cover img');
          return {cls: c.className, ver: c.querySelector('.ver').textContent, cover_ok: !!img && img.complete && img.naturalWidth > 0,
                  thumbs: c.querySelectorAll('.thumbs img').length, last: c === [...document.querySelectorAll('.card')].pop(), txt: c.textContent}; }""")
        # grand-battle (8th card, even count -> half width, paired with monsters): detail strip + links + card
        pg.locator('.card[data-game="grand-battle"] .card-actions [data-detail]').click()
        pg.wait_for_selector("#detail:not([hidden])")
        pg.wait_for_function("document.getElementById('detailMainImg').complete && document.getElementById('detailMainImg').naturalWidth > 0")
        gb_srcs, gb_ok = [], []
        for i in range(GB_N):
            pg.locator(".detail-strip button").nth(i).click(); time.sleep(0.35)
            pg.wait_for_function("document.getElementById('detailMainImg').complete && document.getElementById('detailMainImg').naturalWidth > 0")
            gb_srcs.append(pg.get_attribute("#detailMainImg", "src"))
            gb_ok.append(pg.evaluate("() => { const i = document.getElementById('detailMainImg'); return i.complete && i.naturalWidth > 0; }"))
        r["grand_battle_detail"] = {
            "title": pg.inner_text("#detailTitle").split("\n")[0],
            "version": pg.evaluate("([...document.querySelectorAll('#detail .pill')].find(p => p.textContent.includes('版本')) || {}).textContent || ''"),
            "play_href": pg.get_attribute("#detail [data-play]", "href"),
            "strip_count": pg.locator(".detail-strip button").count(),
            "srcs": gb_srcs, "imgs_ok": all(gb_ok), "unique_srcs": len(set(gb_srcs)) == GB_N,
            "links": pg.evaluate("[...document.querySelectorAll('#detail .detail-actions a')].map(a => a.textContent.trim() + ' -> ' + a.getAttribute('href'))"),
            "has_touch_table": pg.locator("#detail .controls .ctl-table").count() == 2,
        }
        if SAVE_TMP: pg.screenshot(path=SHOT(name, "-grand-battle-detail"))
        pg.locator("#detail .modal-close").click(); time.sleep(0.2)
        r["grand_battle_detail"]["closed"] = pg.locator("#detail").is_hidden()
        r["grand_battle_card"] = pg.evaluate("""() => { const c = document.querySelector('.card[data-game="grand-battle"]'); const img = c.querySelector('.card-cover img');
          return {cls: c.className, ver: c.querySelector('.ver').textContent, cover_ok: !!img && img.complete && img.naturalWidth > 0,
                  cover_src: img && img.getAttribute('src'), thumbs: c.querySelectorAll('.thumbs img').length,
                  thumbs_ok: [...c.querySelectorAll('.thumbs img')].every(i => i.complete && i.naturalWidth > 0),
                  last: c === [...document.querySelectorAll('.card')].pop()}; }""")
        imgs2 = check_imgs(pg)
        r["imgs_broken_after"] = [i["src"] for i in imgs2 if not i["ok"]]
        r["console_errors"], r["page_errors"], r["http_errors"] = cons, perr, bad
        # expectations
        exp = {}
        if is_pages:
            # autorace has no GitHub Pages build → Pages portal links to the main site
            # autorace / skydash have no GitHub Pages build → Pages portal links to the main site
            exp = {"mecha": "https://ach3h.github.io/mecha-roguelike/", "racing": "https://ach3h.github.io/racing-demo/", "pink-siren": "https://ach3h.github.io/gta-demo/", "magic": "https://ach3h.github.io/element-roguelike/", "autorace": "https://achlab.top/autorace/", "skydash": "https://achlab.top/sky-dash/", "monsters": "https://achlab.top/monsters/", "grand-battle": "https://achlab.top/monsters/battle/"}
        else:
            exp = {"mecha": "/mecha/", "racing": "/racing/", "pink-siren": "/gta/" if r["secure"] else "https://achlab.top/gta/", "magic": "/magic/", "autorace": "/autorace/", "skydash": "/sky-dash/", "monsters": "/monsters/", "grand-battle": "/monsters/battle/"}
        r["hrefs_as_expected"] = r["play_hrefs"] == exp
        r["warn_as_expected"] = r["pink_warn_on_card"] == (not r["secure"] and not is_pages) == r["detail"]["warn"]
        hero_flat = " ".join(r["hero"].split())
        r["hero_flat"] = hero_flat
        r["hero_as_expected"] = f"{len(IDS)} 款可玩" in hero_flat and f"{TOTAL_SHOTS} 张实机截图" in hero_flat
        L = r["layout"]; ar_card = next((c for c in L["cards"] if c["id"] == "autorace"), {})
        if name == "desktop":   # 2 columns: odd count → last card spans the row; even count (8) → all half width, in pairs, n/2 rows
            n = len(L["cards"]); half = [c for c in L["cards"] if c["w"] < L["grid_w"] * 0.6]
            if n % 2:
                layout_ok = abs(L["cards"][-1]["w"] - L["grid_w"]) <= 2 and len(half) == n - 1
            else:
                layout_ok = (len(half) == n and not any("card--span" in c["cls"] for c in L["cards"])
                             and [c["x"] for c in L["cards"]] == [0, L["cards"][1]["x"]] * (n // 2) and L["cards"][1]["x"] > 0
                             and all(L["cards"][2*k]["y"] == L["cards"][2*k+1]["y"] for k in range(n // 2))
                             and len({c["y"] for c in L["cards"]}) == n // 2)
        else:                   # single column, every card full width
            layout_ok = all(abs(c["w"] - L["grid_w"]) <= 2 for c in L["cards"])
        CA = L["cover_art"] or {}
        r["layout_ok"] = (layout_ok and "card--portrait" in ar_card.get("cls", "") and "cover--landscape" in ar_card.get("cls", "")
                          and not L["phones"] and CA.get("ok") and abs(CA.get("ratio", 0) - 16 / 9) < 0.01 and CA.get("fit") == "contain"
                          and not L["lap_rush_visible"] and not L["old_name_visible"])
        AD, AL = r["autorace_detail"], r["autorace_lightbox"]
        r["autorace_ok"] = (r["autorace_version"] == AR_VER and AD["title"] == "圈速狂飙" and AR_VER in AD["version"]
                            and AD["detail_cover_ok"] and not AD["lap_rush_visible"]
                            and AD["play_href"] == exp["autorace"] and AD["strip_count"] == AR_N and AD["imgs_ok"] and AD["unique_srcs"]
                            and AD["portrait_panel"] and AD["has_touch_table"] and AD["closed"]
                            and any("github.com/ach3h/auto-racing-roguelike" in x for x in AD["links"])
                            and not any("备用入口" in x for x in AD["links"])
                            and AL["open_index"].startswith(str(AR_N)) and AL["after_next"].startswith("1") and AL["after_prev"].startswith(str(AR_N))
                            and AL["closed"] and AL["thumb_open"].startswith("2"))
        SD, SL, SC = r["skydash_detail"], r["skydash_lightbox"], r["skydash_card"]
        r["skydash_ok"] = (SC["ver"] == SD_VER and SD["title"] == "天空冲刺" and SD_VER in SD["version"]
                           and SD["play_href"] == exp["skydash"] and SD["strip_count"] == SD_N and SD["imgs_ok"] and SD["unique_srcs"]
                           and not SD["portrait_panel"] and SD["has_touch_table"] and SD["closed"]
                           and any("github.com/ach3h/sky-dash" in x for x in SD["links"]) and not any("备用入口" in x for x in SD["links"])
                           and SL["open_index"].startswith(f"{SD_N} / ") and SL["after_next"].startswith("1 / ") and SL["after_prev"].startswith(f"{SD_N} / ")
                           and SL["closed"] and SL["thumb_open"].startswith("2 / ")
                           and "card--portrait" not in SC["cls"] and "card--span" not in SC["cls"] and SC["cover_ok"]
                           and SC["accent2"] == "#79c8f5" and SC["thumbs"] == SD_N)
        MD, MC = r["monsters_detail"], r["monsters_card"]
        r["monsters_ok"] = (MC["ver"] == MV_VER and MV_VER in MD["version"] and MD["title"].startswith("废土锈蚀机械怪物")
                            and MD["play_href"] == exp["monsters"] and r["play_hrefs"].get("monsters") == exp["monsters"]
                            and MD["strip_count"] == MV_N and MD["imgs_ok"] and MD["unique_srcs"] and MD["closed"]
                            and any("github.com/ach3h/monster-viewer" in x for x in MD["links"])
                            and MC["cover_ok"] and MC["thumbs"] == MV_N and MV_RANGE in MC["txt"] and MV_COUNT in MC["txt"]
                            and (("card--span" in MC["cls"]) == (len(IDS) % 2 == 1)))
        GD, GC = r["grand_battle_detail"], r["grand_battle_card"]
        r["grand_battle_ok"] = (GC["ver"] == GB_VER and GB_VER in GD["version"] and GD["title"] == "废土怪物 · 宏大战场演示"
                                and GD["play_href"] == exp["grand-battle"] and r["play_hrefs"].get("grand-battle") == exp["grand-battle"]
                                and GD["strip_count"] == GB_N and GD["imgs_ok"] and GD["unique_srcs"] and GD["closed"] and GD["has_touch_table"]
                                and any("github.com/ach3h/monster-viewer" in x for x in GD["links"])
                                and GC["cover_ok"] and GC["cover_src"] == "images/grand-battle/01-sunset-faction-war.webp"
                                and GC["thumbs"] == GB_N and GC["thumbs_ok"] and GC["last"]
                                and (("card--span" in GC["cls"]) == (len(IDS) % 2 == 1)))
        passed = (r["cards"] == len(IDS) and r["ids"] == IDS
                  and r["layout_ok"] and r["autorace_ok"] and r["skydash_ok"] and r["monsters_ok"] and r["grand_battle_ok"]
                  and r["magic_version"] == "v0.2.0"
                  and r["magic_detail"]["title"] == "元素画线肉鸽"
                  and "v0.2.0" in r["magic_detail"]["version"]
                  and r["magic_detail"]["play_href"] == exp["magic"]
                  and r["magic_detail"]["strip_count"] == 4
                  and r["magic_detail"]["imgs_ok"] and r["magic_detail"]["unique_srcs"]
                  and r["magic_detail"]["closed"]
                  and r["magic_lightbox"]["open_index"].startswith("4")
                  and r["magic_lightbox"]["after_next"].startswith("1")
                  and r["magic_lightbox"]["after_prev"].startswith("4")
                  and r["magic_lightbox"]["closed"]
                  and r["hero_as_expected"]
                  and not r["imgs_broken"] and not r["imgs_broken_after"] and not cons and not perr and not bad
                  and r["hrefs_as_expected"] and r["warn_as_expected"] and r["lightbox"]["closed"] and r["detail"]["closed"]
                  and r["detail"]["strip_current"] == 2 and r["lightbox"]["open_index"].startswith("2"))
        r["PASS"] = passed
        ok &= passed
        report[name] = r
        ctx.close()
    b.close()
print(json.dumps(report, ensure_ascii=False, indent=1))
print("ALL PASS" if ok else "FAILED")
sys.exit(0 if ok else 1)
