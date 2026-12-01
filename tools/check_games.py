"""Open each game entry headless and record console errors / page errors / Godot missing-feature messages."""
import json, sys, time
from playwright.sync_api import sync_playwright
URLS = sys.argv[1:]
out = {}
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--use-gl=swiftshader","--enable-unsafe-swiftshader","--ignore-gpu-blocklist"])
    for u in URLS:
        pg = b.new_page(viewport={"width": 1280, "height": 800})
        cons, perr = [], []
        pg.on("console", lambda m: cons.append(f"{m.type}: {m.text[:200]}") if m.type in ("error",) else None)
        pg.on("pageerror", lambda e: perr.append(str(e)[:200]))
        try:
            pg.goto(u, wait_until="load", timeout=60000); time.sleep(8)
            status = pg.evaluate("(document.getElementById('status-notice')||{}).innerText || ''")
            out[u] = {"title": pg.title(), "secure": pg.evaluate("isSecureContext"), "console_errors": cons, "page_errors": perr, "godot_notice": status.strip()[:300]}
        except Exception as e:
            out[u] = {"error": str(e)[:300]}
        pg.close()
    b.close()
print(json.dumps(out, ensure_ascii=False, indent=1))
