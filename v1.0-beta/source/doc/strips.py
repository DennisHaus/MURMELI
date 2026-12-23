"""Grasshopper-like ribbon strips per tab from the icons."""
import os
import sys
from PIL import Image, ImageDraw, ImageFont
PKG, TMP = sys.argv[1], sys.argv[2]        # package, work folder
IC = os.path.join(PKG, "icons", "png_48", "")
F = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf", 30)
src = open(os.path.join(PKG, "source", "userobjects",
                        "overview.py")).read()
T = {}
exec(src[src.index("T = ["):src.index("\nimport glob")], T)
T = [t for t in T["T"] if not t[0].startswith("Legacy")]
keys = {f.split("_")[0]: IC + f for f in os.listdir(IC)}
S = 48          # icon
G = 14          # gap
S_ = os.path.join(TMP, "strip_%s.png")
def strip(tab, groups, out):
    cols = []
    for _, names in groups:
        ks = [n.split()[0] for n in names]
        cols.append([ks[i:i + 2] for i in range(0, len(ks), 2)])
    ncol = sum(len(c) for c in cols)
    W = 24 + ncol * (S + G) + (len(cols) - 1) * 18 + 10
    W = max(W, int(F.getlength(tab)) + 70)
    H = 20 + 2 * S + G + 20 + 46
    im = Image.new("RGB", (W, H), (226, 226, 226))
    d = ImageDraw.Draw(im)
    x = 20
    for gi, c in enumerate(cols):
        if gi:
            d.line([(x - 12, 18), (x - 12, 2 * S + G + 22)], fill=(170, 170, 170), width=2)
        for pair in c:
            for r, k in enumerate(pair):
                ic = Image.open(keys[k]).convert("RGBA")
                im.paste(ic, (x, 20 + r * (S + G)), ic)
            x += S + G
        x += 18
    d.rectangle([0, H - 46, W, H], fill=(40, 40, 40))
    d.text((14, H - 40), tab, font=F, fill=(240, 240, 240))
    d.text((W - 34, H - 42), "+", font=F, fill=(240, 240, 240))
    im.save(out)
    return out
if __name__ == "__main__":
    for tab, groups in T:
        strip(tab, groups, S_ % tab.split()[0])
    # whole ribbon in one row
    ims = [Image.open(S_ % t.split()[0]) for t, _ in T]
    W = sum(i.width for i in ims) + 10 * (len(ims) - 1)
    full = Image.new("RGB", (W, ims[0].height), "white")
    x = 0
    for i in ims:
        full.paste(i, (x, 0)); x += i.width + 10
    full.save(S_ % "all")
    print([i.size for i in ims], full.size)
