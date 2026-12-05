import sys
from playwright.sync_api import sync_playwright
src, out_png, out_jpg = sys.argv[1:4]
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    pg = b.new_page(viewport={"width":1080,"height":1350})
    pg.goto("file://"+src); pg.wait_for_timeout(600)
    pg.screenshot(path=out_png, type="png")
    pg.screenshot(path=out_jpg, type="jpeg", quality=92)
    b.close()
