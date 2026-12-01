"""Capture live gameplay screenshots of the racing demo (deployed build)."""
import sys, time
from playwright.sync_api import sync_playwright
URL = sys.argv[1] if len(sys.argv) > 1 else "http://43.108.10.135/racing/"
OUT = "/tmp/gp"
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--use-gl=swiftshader","--enable-unsafe-swiftshader","--ignore-gpu-blocklist"])
    pg = b.new_page(viewport={"width": 1440, "height": 900})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL, wait_until="load"); time.sleep(4)
    pg.mouse.click(720, 450); time.sleep(0.5)
    pg.keyboard.down("KeyW"); time.sleep(3.5)
    pg.keyboard.down("KeyA"); time.sleep(0.6); pg.keyboard.up("KeyA")
    time.sleep(0.8)
    pg.screenshot(path=f"{OUT}/racing_chase.png")
    pg.keyboard.up("KeyW")
    pg.keyboard.press("Digit1"); time.sleep(2.0)
    pg.screenshot(path=f"{OUT}/racing_top.png")
    pg.keyboard.press("KeyG"); time.sleep(1.5)
    pg.screenshot(path=f"{OUT}/racing_garage.png")
    print("pageerrors:", errs)
    b.close()
