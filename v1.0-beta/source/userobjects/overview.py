from PIL import Image, ImageDraw, ImageFont
P = "../../"
F = "/usr/share/fonts/truetype/liberation/LiberationSans-"
f = ImageFont.truetype(F + "Regular.ttf", 12)
fs = ImageFont.truetype(F + "Regular.ttf", 12)
fb = ImageFont.truetype(F + "Bold.ttf", 14)
# Tabs, groups and order: the component list of the website
# (content.js in the repository root), so both stay the same.
import json, re


def site_tabs():
    js = open(P + "../content.js", encoding="utf-8").read()
    b = js[js.find("beta: {"):]
    m = re.search(r"tabs: \[(.*?)\]", b, re.S)
    tabs = re.findall(r'"([^"]+)"', m.group(1))
    out = {}
    for num, tab, sec, name in re.findall(
            r'num: "(\d+)", tab: (\d+), section: "([^"]*)", '
            r'name: "([^"]+)"', b):
        groups = out.setdefault(tabs[int(tab)], {})
        groups.setdefault(sec, []).append(num + " " + name)
    return [(t, list(g.items())) for t, g in out.items()]


T = site_tabs() + [
    ("Legacy (Rhino 7, not in the plug-in)", [
        ("", ["L1 DXF R7", "L2 STL R7"])]),
]

import glob, os
ICONS = sorted(glob.glob(P + "icons/png_48/*.png"))


def icon(num, name):
    slug = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
    cands = [p for p in ICONS
             if os.path.basename(p).split("_")[0] == num]
    for p in cands:
        if os.path.basename(p)[:-4].split("_", 1)[-1] in slug:
            return p
    return cands[0]
CW, RH, W = 150, 100, 960
H = 60
for tab, groups in T:
    H += 40
    for g, items in groups:
        H += (18 if g else 0) + RH * ((len(items) + 5) // 6)
img = Image.new("RGB", (W, H), "white")
d = ImageDraw.Draw(img)
d.text((20, 20), "MURMELI 1.0", fill="black", font=fb)
y = 60
for tab, groups in T:
    d.text((20, y), tab, fill="black", font=fb)
    d.line((20, y + 20, W - 20, y + 20), fill="black")
    y += 32
    for g, items in groups:
        if g:
            d.text((20, y), g, fill=(120, 120, 120), font=fs)
            y += 18
        for i, it in enumerate(items):
            k, name = it.split(" ", 1)
            x = 20 + CW * (i % 6)
            yy = y + RH * (i // 6)
            p = icon(k, name)
            im = Image.open(p).convert("RGBA")
            sm = Image.open(p.replace("png_48", "png_24")) \
                .convert("RGBA")
            img.paste(im, (x, yy), im)
            img.paste(sm, (x + 64, yy + 12), sm)
            d.text((x, yy + 58), k + "  " + name, fill="black",
                   font=f)
        y += RH * ((len(items) + 5) // 6)
    y += 8
img.save(P + "MURMELI_1.0_overview.png")
print(img.size)
