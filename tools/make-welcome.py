"""Makes art/welcome.jpg, the welcome screen's picture, from Tommy's wallpaper.

    python3 tools/make-welcome.py <wallpaper.png>

The wallpaper (1185 x 2576, made for MNTL, 2026-12-17) is not kept in the
repo: it is 2.5 MB, and only this copy of it is served. It comes with MNTL and
"Mind. Nutrition. Training. Lifestyle." painted in at the bottom; the app sets
those as real text, sharp at any size, so here they go under the floor's own
black, from just below his feet down. The rest is the picture as it was, saved
as a JPEG at 80% (about 220 KB).

A new wallpaper is a new run of this; measure its feet and lettering first
(the two fractions below), or the fade lands on his calves.

No Pillow on this Mac, so the browser the suites already use does the drawing.
The picture goes in as data, not a file:// URL, so the canvas may be read back.
"""
import base64
import pathlib
import sys

from playwright.sync_api import sync_playwright

FADE_FROM = 0.893   # just below his feet
BLACK_FROM = 0.908  # above the painted lettering, which starts at about 0.93

src = pathlib.Path(sys.argv[1])
out = pathlib.Path(__file__).resolve().parent.parent / "art" / "welcome.jpg"
url = "data:image/png;base64," + base64.b64encode(src.read_bytes()).decode()

with sync_playwright() as p:
    b = p.chromium.launch()
    jpeg, w, h = b.new_page().evaluate("""async ([u, from, solid]) => {
      const img = new Image(); img.src = u; await img.decode();
      const c = document.createElement('canvas'); c.width = img.width; c.height = img.height;
      const x = c.getContext('2d'); x.drawImage(img, 0, 0);
      const top = Math.round(img.height * from), black = Math.round(img.height * solid);
      const g = x.createLinearGradient(0, top, 0, black);
      g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(1, 'rgba(0,0,0,1)');
      x.fillStyle = g; x.fillRect(0, top, img.width, black - top);
      x.fillStyle = '#000'; x.fillRect(0, black, img.width, img.height - black);
      return [c.toDataURL('image/jpeg', 0.8), img.width, img.height];
    }""", [url, FADE_FROM, BLACK_FROM])
    b.close()

out.parent.mkdir(exist_ok=True)
out.write_bytes(base64.b64decode(jpeg.split(",", 1)[1]))
print(f"{out.relative_to(out.parent.parent)}: {w} x {h}, {out.stat().st_size // 1024} KB")
