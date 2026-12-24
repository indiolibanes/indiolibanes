"""Render supernova.html to the README assets.

Needs playwright, Pillow, and three.module.js + three.core.js (npm i three).
Usage: python render.py <path to node_modules/three/build>
"""
import base64, functools, http.server, io, pathlib, shutil, sys, tempfile, threading
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

here = pathlib.Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as tmp:
    for name in ("three.module.js", "three.core.js"):
        shutil.copy(pathlib.Path(sys.argv[1]) / name, tmp)
    shutil.copy(here / "supernova.html", tmp)
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=tmp)
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--use-gl=swiftshader", "--enable-unsafe-swiftshader"])
        page = browser.new_page()
        page.goto(f"http://127.0.0.1:{server.server_port}/supernova.html")
        page.wait_for_function("window.ready")
        mask = Image.new("L", (1280, 600), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, 1279, 599), 44, fill=255)
        mask = mask.resize((640, 300), Image.LANCZOS)
        frames = []
        for i in range(100):
            data = page.evaluate("t => window.frame(t)", i / 100).split(",")[1]
            im = Image.open(io.BytesIO(base64.b64decode(data))).convert("RGBA")
            im.putalpha(mask)
            frames.append(im)
        browser.close()
    server.shutdown()
out = here.parent
frames[0].save(out / "supernova.webp", save_all=True, append_images=frames[1:],
               duration=50, loop=0, quality=72, method=4)
frames[52].save(out / "supernova-static.webp", quality=85)
