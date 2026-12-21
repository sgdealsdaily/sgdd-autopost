"""Locked SG Deals Daily card design -> 1080x1350 JPEG, with an automatic overflow check."""
import glob
import html as H
import os
import re

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _fonts():
    out = ""
    for p in sorted(glob.glob(os.path.join(ROOT, "node_modules/@fontsource/*"))):
        for f in sorted(os.listdir(p)):
            if re.fullmatch(r"\d+(-italic)?\.css", f):
                out += f'<link rel="stylesheet" href="file://{os.path.abspath(p)}/{f}">'
    return out


def badge_size(s):
    n = len(s)
    return 48 if n <= 2 else 44 if n == 3 else 40 if n <= 5 else 30


def page(c, rows):
    r = "".join(f'''<div class="row" style="display:flex;align-items:center;gap:28px;background:{c['card']};border-radius:20px;padding:22px">
<div style="width:150px;height:104px;flex-shrink:0;background:{c['acc']};color:{c['bg']};border-radius:14px;display:flex;align-items:center;justify-content:center;font-family:'Archivo Black';font-size:{badge_size(b)}px;text-align:center;line-height:1">{H.escape(b)}</div>
<div class="txt" style="display:flex;flex-direction:column;gap:4px;min-width:0"><div style="font-size:38px;font-weight:700;white-space:nowrap">{H.escape(t)}</div><div style="font-size:24px;color:{c['sub']};white-space:nowrap">{H.escape(s)}</div></div></div>''' for b, t, s in rows)
    return f'''<!doctype html><html><head><meta charset="utf-8">{_fonts()}</head><body style="margin:0">
<div id="root" style="width:1080px;height:1350px;box-sizing:border-box;padding:72px;background:{c['bg']};color:#fff;font-family:Inter,sans-serif;display:flex;flex-direction:column;gap:44px;overflow:hidden">
<div style="display:flex;flex-direction:column;gap:10px"><div style="font-size:26px;font-weight:700;letter-spacing:4px;color:{c['acc']}">{H.escape(c['top'])}</div>
<h1 id="h" style="margin:0;font-family:'Archivo Black';font-size:104px;line-height:0.95;font-weight:400;white-space:nowrap">{c['cat']} DEALS<br>TODAY</h1></div>
<div id="rows" style="display:flex;flex-direction:column;gap:16px;flex-grow:1">{r}</div>
<div id="foot" style="display:flex;justify-content:space-between;font-size:26px;font-weight:700"><div style="color:{c['acc']}">@sgdealsdaily</div><div style="color:{c['sub']}">{H.escape(c['foot'])}</div></div></div>
<script>document.fonts.ready.then(()=>{{const h=document.getElementById('h');let s=104;while(h.scrollWidth>936&&s>60){{s-=2;h.style.fontSize=s+'px'}}}})</script></body></html>'''

CHECK_JS = """() => {
  const probs = [];
  document.querySelectorAll('.row').forEach((r, i) => {
    const t = r.querySelector('.txt'); const rr = r.getBoundingClientRect();
    t.querySelectorAll('div').forEach(d => {
      const right = d.getBoundingClientRect().left + d.scrollWidth;
      if (d.scrollWidth > d.clientWidth + 1 || right > rr.right - 22) probs.push('row ' + (i+1) + ' text too wide');
    });
  });
  const rows = document.getElementById('rows').getBoundingClientRect();
  const foot = document.getElementById('foot').getBoundingClientRect();
  const last = [...document.querySelectorAll('.row')].pop();
  if (last && last.getBoundingClientRect().bottom > foot.top) probs.push('rows overlap footer');
  if (foot.bottom > 1350 - 40) probs.push('footer pushed off the card');
  return probs;
}"""


def render(c: dict, rows: list[tuple], out_path: str) -> list[str]:
    """Render one category card. Returns a list of layout problems (empty = OK)."""
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    html_path = out_path.rsplit(".", 1)[0] + ".html"
    with open(html_path, "w") as f:
        f.write(page(c, rows))
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1080, "height": 1350})
        pg.goto("file://" + os.path.abspath(html_path))
        pg.wait_for_timeout(900)
        probs = pg.evaluate(CHECK_JS)
        pg.screenshot(path=out_path, type="jpeg", quality=92)
        b.close()
    os.remove(html_path)
    return probs
