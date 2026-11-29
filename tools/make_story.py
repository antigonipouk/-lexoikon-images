"""Build a 1080x1920 Instagram story around a finished post image.
Usage: python3 tools/make_story.py <post.png> <out.png> <LETTER> [bg]
Fonts are read from tools/fonts/ (same as render.py).
"""
import sys, asyncio, pathlib
from playwright.async_api import async_playwright

HERE = pathlib.Path(__file__).parent
FONTS = HERE / "fonts"

def html(post: pathlib.Path, letter: str, bg: str) -> str:
    return f"""<!doctype html><html lang="el"><head><meta charset="utf-8"><style>
@font-face{{font-family:'Commissioner';src:url('file://{FONTS}/Commissioner.ttf');font-weight:100 900;}}
body{{margin:0}}
</style></head><body>
<div style="width:1080px;height:1920px;background:{bg};display:flex;flex-direction:column;align-items:center;justify-content:center;gap:34px;font-family:'Commissioner',sans-serif;color:#1F1A17">
 <div style="display:flex;flex-direction:column;align-items:center;gap:18px">
  <div style="font-size:34px;font-weight:700;letter-spacing:0.16em">ΝΕΑ ΛΕΞΗ · {letter}</div>
 </div>
 <img src="{post.resolve().as_uri()}" style="width:880px;height:1100px;display:block;border:3px solid #1F1A17;border-radius:28px;box-shadow:14px 14px 0 #1F1A17">
</div></body></html>"""

async def main(post, out, letter, bg):
    tmp = pathlib.Path(out).resolve().with_suffix(".html")
    tmp.write_text(html(pathlib.Path(post), letter, bg))
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--allow-file-access-from-files"])
        pg = await b.new_page(viewport={"width": 1080, "height": 1920})
        await pg.goto(tmp.as_uri())
        await pg.evaluate("document.fonts.ready")
        await pg.wait_for_timeout(300)
        await pg.screenshot(path=out, clip={"x": 0, "y": 0, "width": 1080, "height": 1920})
        await b.close()
    tmp.unlink()

if __name__ == "__main__":
    a = sys.argv
    asyncio.run(main(a[1], a[2], a[3], a[4] if len(a) > 4 else "#F2E3C6"))
