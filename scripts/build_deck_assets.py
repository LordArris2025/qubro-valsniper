"""Render the deck backgrounds and the 3:2 project thumbnail from docs/brand (needs playwright).
   python scripts/build_deck_assets.py
Writes docs/submission/deck/figures/bg-content.png, bg-title.png and docs/submission/media/00-thumbnail-3x2.png.
"""
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "docs" / "submission" / "deck" / "figures"
BRAND = ROOT / "docs" / "brand"
mark = (BRAND / "logo-mark.svg").read_text()
lock = (BRAND / "logo-lockup.svg").read_text()

BASE = """<!doctype html><meta charset=utf-8><style>
*{box-sizing:border-box}html,body{margin:0;width:__W__px;height:__H__px;overflow:hidden;background:#0a0e14;font-family:Inter,Arial,sans-serif}
.glow{position:absolute;inset:0;background:
 radial-gradient(900px 620px at 8% -8%, rgba(45,212,191,.16), transparent 62%),
 radial-gradient(800px 560px at 100% 105%, rgba(167,139,250,.12), transparent 62%)}
.dots{position:absolute;inset:0;background-image:radial-gradient(rgba(255,255,255,.055) 1.2px, transparent 1.4px);background-size:44px 44px;
 -webkit-mask-image:linear-gradient(180deg,#000 0%,transparent 85%);mask-image:linear-gradient(180deg,#000 0%,transparent 85%)}
.top{position:absolute;left:0;right:0;top:0;height:5px;background:linear-gradient(90deg,#2dd4bf,#a78bfa 60%,transparent)}
</style><body><div class=glow></div><div class=dots></div>__BODY__"""

def page(body, w=1920, h=1080):
    return BASE.replace("__W__", str(w)).replace("__H__", str(h)).replace("__BODY__", body)

content = '<div class=top></div><div style="position:absolute;left:1744px;top:44px;width:84px;height:84px">' + mark.replace("<svg ", '<svg width="84" height="84" ') + '</div><div style="position:absolute;left:84px;right:84px;top:1004px;height:1px;background:rgba(255,255,255,.08)"></div>'
title = ('<div class=top></div><div style="position:absolute;left:1180px;top:-120px;width:1000px;height:1000px;opacity:.07">' + mark.replace("<svg ", '<svg width="1000" height="1000" ') + '</div>')
thumb = ('<div class=top></div><div style="position:absolute;left:96px;top:300px;width:1308px">' + lock.replace("<svg ", '<svg width="1308" height="286" ') + '</div>'
         '<div style="position:absolute;left:100px;top:640px;width:1300px;color:#e6edf3;font-size:46px;line-height:1.25">Pre-match Operator tendency dossiers from official GRID data: measured metrics, evidence rounds, and a brief that can only cite what it was given.</div>'
         '<div style="position:absolute;left:100px;top:880px;color:#8fa0b8;font-size:28px;letter-spacing:.06em">Cloud9 x JetBrains: Sky\'s the Limit Hackathon 2026 · Category 1</div>')

with sync_playwright() as p:
    b = p.chromium.launch()
    for name, body, w, h, out in [
        ("content", content, 1920, 1080, FIG / "bg-content.png"),
        ("title", title, 1920, 1080, FIG / "bg-title.png"),
        ("thumb", thumb, 1500, 1000, ROOT / "docs" / "submission" / "media" / "00-thumbnail-3x2.png"),
    ]:
        pg = b.new_page(viewport={"width": w, "height": h})
        pg.set_content(page(body, w, h)); pg.screenshot(path=str(out)); pg.close(); print("wrote", out.relative_to(ROOT))
    b.close()
