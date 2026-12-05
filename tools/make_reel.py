"""Build a ~10 s vertical Instagram Reel (1080x1920 MP4) from a post artboard (.dc.html).
The card reveals in steps: headword -> definition -> example -> derivatives, etymology and share line.
Usage: python3 tools/make_reel.py <post.dc.html> <out.mp4>
Needs ffmpeg, Chrome at /usr/bin/google-chrome, playwright, and fonts in tools/fonts/ (see render.py).
"""
import sys, asyncio, pathlib, subprocess, tempfile
from playwright.async_api import async_playwright

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from render import to_html  # noqa: E402

W, H, POST_H = 1080, 1920, 1350
TOP = (H - POST_H) // 2
# seconds each step stays on screen, and crossfade length between steps
HOLD = [1.6, 2.4, 3.0, 3.6]
FADE = 0.5
FPS = 30

# JS: which elements are visible at each step (0..3)
STEP_JS = """(step) => {
  const root = document.querySelector('body > div');
  const header = root.querySelector('header');
  const footer = root.querySelector('footer');
  const card = [...root.children].find(e => e.tagName === 'DIV' && e.style.boxShadow);
  const kids = [...card.children];
  const show = (el, on) => { if (el) el.style.opacity = on ? '1' : '0'; };
  show(header, true);
  kids.forEach((k, i) => show(k, i === 0 || (i === 1 && step >= 1) || (i === 2 && step >= 2) || (i >= 3 && step >= 3)));
  show(footer, step >= 3);
}"""


async def frames(html_path: pathlib.Path, outdir: pathlib.Path, bg_from_root=True):
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--allow-file-access-from-files"])
        pg = await b.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
        await pg.goto(html_path.as_uri())
        await pg.evaluate("document.fonts.ready")
        # centre the 1080x1350 artboard on a 1080x1920 page in the artboard's own colour
        await pg.evaluate(f"""() => {{
          const root = document.querySelector('body > div');
          const bg = getComputedStyle(root).backgroundColor;
          document.body.style.background = bg;
          document.body.style.height = '{H}px';
          document.body.style.overflow = 'hidden';
          root.style.marginTop = '{TOP}px';
          root.style.overflow = 'visible';
        }}""")
        await pg.wait_for_timeout(300)
        paths = []
        for step in range(4):
            await pg.evaluate(STEP_JS, step)
            await pg.wait_for_timeout(50)
            out = outdir / f"step{step}.png"
            await pg.screenshot(path=str(out), clip={"x": 0, "y": 0, "width": W, "height": H})
            paths.append(out)
        await b.close()
    return paths


def encode(stills, out):
    cmd = ["ffmpeg", "-y", "-loglevel", "error"]
    for i, s in enumerate(stills):
        dur = HOLD[i] + (FADE if i < len(stills) - 1 else 0)
        cmd += ["-loop", "1", "-t", f"{dur}", "-framerate", str(FPS), "-i", str(s)]
    cmd += ["-f", "lavfi", "-t", f"{sum(HOLD) + 0.1}", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100"]
    chain, prev, offset = [], "0:v", 0.0
    for i in range(1, len(stills)):
        offset += HOLD[i - 1]
        lab = f"v{i}"
        chain.append(f"[{prev}][{i}:v]xfade=transition=fade:duration={FADE}:offset={offset:.2f}[{lab}]")
        prev = lab
    chain.append(f"[{prev}]format=yuv420p[vout]")
    cmd += ["-filter_complex", ";".join(chain), "-map", "[vout]", "-map", f"{len(stills)}:a",
            "-c:v", "libx264", "-profile:v", "high", "-preset", "medium", "-crf", "18", "-r", str(FPS),
            "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", str(out)]
    subprocess.run(cmd, check=True)


def main(inp, out):
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)
        html = d / "reel.html"
        html.write_text(to_html(pathlib.Path(inp).read_text()))
        stills = asyncio.run(frames(html, d))
        encode(stills, out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
