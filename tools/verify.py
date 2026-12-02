"""Headless verification of the portal (desktop 1440x900 + mobile 390x844).
Usage: python tools/verify.py [url] [--shots]   (uses system /usr/bin/google-chrome)
Default url: https://achlab.top/"""
import json, sys, time
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright

SAVE = "--shots" in sys.argv
args = [a for a in sys.argv[1:] if a != "--shots"]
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
             "imgs_total": len(imgs), "imgs_broken": [i["src"] for i in imgs if not i["ok"]]}
        r["play_hrefs"] = pg.evaluate("Object.fromEntries([...document.querySelectorAll('.card [data-play]')].map(a => [a.dataset.play, a.getAttribute('href')]))")
        r["pink_warn_on_card"] = pg.locator('.card [data-secure-warn="pink-siren"]').count() > 0
        if SAVE:
            pg.screenshot(path=f"previews/portal-{name}.png", full_page=False)
            pg.screenshot(path=f"previews/portal-{name}-full.png", full_page=True)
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
        imgs2 = check_imgs(pg)
        r["imgs_broken_after"] = [i["src"] for i in imgs2 if not i["ok"]]
        r["console_errors"], r["page_errors"], r["http_errors"] = cons, perr, bad
        # expectations
        exp = {}
        if is_pages:
            exp = {"mecha": "https://ach3h.github.io/mecha-roguelike/", "racing": "https://ach3h.github.io/racing-demo/", "pink-siren": "https://ach3h.github.io/gta-demo/"}
        else:
            exp = {"mecha": "/mecha/", "racing": "/racing/", "pink-siren": "/gta/" if r["secure"] else "https://achlab.top/gta/"}
        r["hrefs_as_expected"] = r["play_hrefs"] == exp
        r["warn_as_expected"] = r["pink_warn_on_card"] == (not r["secure"] and not is_pages) == r["detail"]["warn"]
        passed = (r["cards"] == 3 and not r["imgs_broken"] and not r["imgs_broken_after"] and not cons and not perr and not bad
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
