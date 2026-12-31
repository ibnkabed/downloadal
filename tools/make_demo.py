"""The moving demo of README.md: python tools/make_demo.py  ->  .github/readme/demo.gif

The program's own page (app/static/index.html) in a hidden browser, answered with made-up data: no iPhone, account or program is
touched. Needs playwright, Microsoft Edge, Pillow and ffmpeg.
"""
from __future__ import annotations

import io
import json
import re
import subprocess
import tempfile
import time
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / ".github" / "readme" / "demo.gif"
VERSION = re.search(r'VERSION = "([\d.]+)"', (ROOT / "app/dl/paths.py").read_text(encoding="utf-8"))[1]
PAGE = (ROOT / "app/static/index.html").read_text(encoding="utf-8")
for mark, text in {"{{OS}}": "win", "{{SECRET}}": "demo", "{{LANG}}": "en", "{{DIR}}": "ltr"}.items():
    PAGE = PAGE.replace(mark, text)
NOW, DAY, UDID = time.time(), 86400, "demo"
FRAME = """<!DOCTYPE html><meta charset="utf-8"><style>
body{margin:0;width:1000px;height:760px;background:#0b1628;color:#fff;font-family:"Segoe UI",sans-serif;overflow:hidden}
iframe{position:absolute;right:44px;top:20px;width:420px;height:720px;border:1px solid #3a4458;border-radius:14px;background:#202020}
div{position:absolute;left:48px;top:0;width:440px;height:760px;display:flex;flex-direction:column;justify-content:center}
img{width:76px;margin-bottom:26px} h1{font-size:38px;line-height:1.2;margin:0 0 14px} p{font-size:22px;line-height:1.45;margin:0;color:#b9c6dc}</style>
<div><img src="/static/logo.png"><h1></h1><p></p></div><iframe src="/app"></iframe>"""


def app(key: str, name: str, version: str, new: bool = False) -> dict:
    return {"key": f"io.github.ibnkabed.{key}", "name": name, "version": version, "icon": True, "added_at": NOW + 3600 if new else NOW - DAY, "folder": ""}


def on_phone(a: dict, left: float, version: str = "", update: bool = False) -> dict:
    return {"app": a["key"], "udid": UDID, "version": version or a["version"], "left_s": left * DAY, "saved": True, "attention": "", "refusal": 0, "waiting": False, "update": update}


def state(apps=(), installed=(), job=None, renewal: float = 0) -> dict:
    return {"version": VERSION, "settings": {"autostart": False, "auto_renew": True, "renew_every_days": 5, "apple_id": "name@example.com"}, "limit": 3,
            "devices": [{"udid": UDID, "name": "iPhone", "ios": "26.2", "connection": "wifi"}], "apps": list(apps), "installed": list(installed),
            "job": job, "phase": None, "busy": bool(job and not job.get("done")), "searching": False, "skipped": None, "next_renewal": renewal and NOW + renewal * DAY}


MIZAN, SIHHA, FILM = app("mizan", "Mizan", "1.3.1"), app("sihha", "Sihha", "2.0.1"), app("cinema-taste", "Cinema Taste", "2.0.1")
FRESH = {**MIZAN, "added_at": NOW + 3600}


def job(step: str, progress: float, **more) -> dict:
    return {"app": MIZAN["key"], "started": 1, "step": step, "progress": progress, "renewal": False, "error": "", "done": False, "ask": None, **more}


HOME = [on_phone(MIZAN, 6.9), on_phone(SIHHA, 4.2)]
SCENES = [  # seconds, heading, line, state
    (2.5, "Downloadal", "Installs iPhone apps from your Windows PC or Mac, free, with your own Apple Account.", state()),
    (2.5, "Picks it up by itself", "Download an app’s IPA file. It appears here, ready to install.", state([FRESH])),
    (2.5, "One press", "Your password goes to Apple only.", state([MIZAN], job=job("signing-in", .15, ask={"kind": "password"}))),
    (1, "One press", "Signed with your own free account.", state([MIZAN], job=job("signing", .45))),
    (.75, "One press", "Signed with your own free account.", state([MIZAN], job=job("installing", .7))),
    (.75, "One press", "Signed with your own free account.", state([MIZAN], job=job("installing", .95))),
    (2.5, "Installed", "The app is on your iPhone.", state([MIZAN], [on_phone(MIZAN, 6.99)], job("", 1, done=True))),
    (3, "Renews by itself", "A free account’s apps work for 7 days. Downloadal renews them before that, over Wi-Fi.", state([MIZAN, SIHHA, FILM], HOME, renewal=2)),
    (2, "Renews by itself", "Nothing to press, and it need not stay open.",
     state([MIZAN, SIHHA, FILM], HOME, {**job("signing", .5, renewal=True), "app": SIHHA["key"]}, renewal=2)),
    (3, "Updates", "Download a newer file and the button becomes Update now.",
     state([MIZAN, {**SIHHA, "version": "2.0.1"}, FILM], [HOME[0], on_phone(SIHHA, 4.9, "2.0.0", True)], renewal=2)),
    (3, "Free and open source", "For Windows and Mac.\ndownloadal.pages.dev", state([MIZAN, SIHHA, FILM], HOME, renewal=2)),
]


def main() -> None:
    now = {"state": SCENES[0][3]}

    def answer(route) -> None:
        path = route.request.url.split("demo.test", 1)[1].split("?")[0]
        if path.startswith("/api/"):
            route.fulfill(content_type="application/json", body=json.dumps(now["state"]))
        elif path.startswith("/icon/"):
            name = path.rsplit(".", 1)[1].split("-")[0]
            route.fulfill(path=str(ROOT / "site/img" / f"{name}.png"))
        elif path == "/static/logo.png":
            route.fulfill(path=str(ROOT / "app/static/logo.png"))
        else:
            route.fulfill(content_type="text/html; charset=utf-8", body=PAGE if path == "/app" else FRAME)

    shots, times = [], []
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge")
        page = browser.new_page(viewport={"width": 1000, "height": 760}, color_scheme="dark")
        page.route("**/*", answer)
        page.goto("http://demo.test/")
        inner = page.frame(url="http://demo.test/app")
        inner.wait_for_selector("#ver:not(:empty)")
        for seconds, head, line, s in SCENES:
            now["state"] = s
            inner.evaluate("api('state')")
            page.evaluate("([h, t]) => { document.querySelector('h1').textContent = h; document.querySelector('p').innerText = t; }", [head, line])
            if inner.query_selector("#pw"):
                inner.fill("#pw", "made-up-word")
            page.wait_for_timeout(450)
            shots.append(Image.open(io.BytesIO(page.screenshot())).convert("RGB").resize((760, 578), Image.LANCZOS))
            times.append(int(seconds * 1000))
        browser.close()
    sheet = Image.new("RGB", (760, 578 * len(shots)))
    for i, shot in enumerate(shots):
        sheet.paste(shot, (0, 578 * i))
    with tempfile.TemporaryDirectory() as tmp:      # ffmpeg's palette keeps both the dark greys and the small reds and greens
        sheet.save(f"{tmp}/sheet.png")
        subprocess.run(["ffmpeg", "-v", "error", "-i", f"{tmp}/sheet.png", "-vf", "palettegen=max_colors=255:reserve_transparent=0", f"{tmp}/colours.png"], check=True)
        colours = Image.open(f"{tmp}/colours.png").convert("RGB")
        palette = Image.new("P", (1, 1))
        palette.putpalette([c for xy in ((x, y) for y in range(16) for x in range(16)) for c in colours.getpixel(xy)])
    frames = [x.quantize(palette=palette, dither=Image.Dither.NONE) for x in shots]
    frames[0].save(OUT, save_all=True, append_images=frames[1:], duration=times, loop=0, optimize=True)
    print(f"{OUT}: {OUT.stat().st_size // 1024} KB, {sum(times) / 1000:.0f} s")


if __name__ == "__main__":
    main()
