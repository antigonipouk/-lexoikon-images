"""Render a .dc.html post/artboard to PNG with local fonts.
Usage: python3 render.py <in.dc.html> <out.png> <width> <height>
"""
import re, sys, json, asyncio, pathlib
from playwright.async_api import async_playwright

FONTS = pathlib.Path(__file__).parent / "fonts"
FACES = f"""
@font-face{{font-family:'GFS Didot';src:url('file://{FONTS}/GFSDidot.ttf');}}
@font-face{{font-family:'Literata';src:url('file://{FONTS}/Literata.ttf');font-style:normal;font-weight:200 900;}}
@font-face{{font-family:'Literata';src:url('file://{FONTS}/Literata-Italic.ttf');font-style:italic;font-weight:200 900;}}
@font-face{{font-family:'Commissioner';src:url('file://{FONTS}/Commissioner.ttf');font-weight:100 900;}}
"""

def to_html(src: str) -> str:
    body = re.search(r"<x-dc>(.*)</x-dc>", src, re.S).group(1)
    body = re.sub(r"<helmet>.*?</helmet>", "", body, flags=re.S)
    props = json.loads(re.search(r"data-props='(.*?)'", src, re.S).group(1))
    for k, v in props.items():
        if isinstance(v, dict) and "default" in v:
            body = body.replace("{{" + k + "}}", str(v["default"]))
    return f"<!doctype html><html lang='el'><head><meta charset='utf-8'><style>{FACES}body{{margin:0}}</style></head><body>{body}</body></html>"

async def main(inp, out, w, h):
    html = to_html(pathlib.Path(inp).read_text())
    tmp = pathlib.Path(out).resolve().with_suffix(".html")
    tmp.write_text(html)
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--allow-file-access-from-files"])
        pg = await b.new_page(viewport={"width": w, "height": h}, device_scale_factor=1)
        await pg.goto(tmp.as_uri())
        await pg.evaluate("document.fonts.ready")
        await pg.wait_for_timeout(300)
        await pg.screenshot(path=out, clip={"x": 0, "y": 0, "width": w, "height": h})
        await b.close()

if __name__ == "__main__":
    asyncio.run(main(sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])))
